"""Adversarial post-synthesis checks on unseen, simulated publisher pages."""
from copy import deepcopy
import random
import unittest
from unittest.mock import patch
from eagle_teacher import open_research as r
from eagle_teacher import research_presentation as p
from eagle_teacher import multi_fact, causal_research, self_review

DAY='2026-12-22'
A='https://www.britannica.com/topic/example'
B='https://www.si.edu/example'
C='https://www.loc.gov/exhibits/example'

class Lesson60(unittest.TestCase):
    def build(self,subject='Example Gallery',year=1905):
        req=r.parse(subject+' nedir? Araştır.')
        c=multi_fact.Collector(req,DAY)
        pages={A:f'<p>{subject} is a museum.</p><p>{subject} was founded in {year}.</p>',
               B:f'<p>{subject} is a public museum.</p><p>{subject} was established in {year}.</p>',
               C:f'<p>{subject} is located in London.</p>'}
        z=r.run(req,as_of=DAY,web_enabled=True,searcher=lambda *x:[{'url':u} for u in pages],fetch=pages.get,
                allow_partial=True,observe_page=c.page)
        z=c.apply(z,subject)
        self.assertTrue(z['ok'],z)
        self.assertEqual(z['teacher_self_review']['status'],'passed')
        return z,c

    def verify(self,z,c):
        return self_review.review(z,c.rows,c.request,c.as_of,topic=c.request.label)

    def blocked(self,z):
        self.assertFalse(z['ok'],z)
        self.assertEqual(z['teacher_self_review']['status'],'blocked')
        self.assertEqual(z['verification_status'],'unverified')
        self.assertFalse(z['research_sources'])
        self.assertNotIn('research_claims',z)
        self.assertNotIn('research_causal_claims',z)

    def test_valid_unseen_topics(self):
        rng=random.Random(60)
        for i in range(50):
            subject='Archive '+''.join(rng.choices('abcdefgjklmnpqrstuvz',k=8))
            z,c=self.build(subject,rng.randint(1000,2020))
            self.assertEqual(z['teacher_self_review']['checked_claims'],3)

    def test_injected_extra_text(self):
        z,c=self.build()
        z['answer']+=' It has twenty secret chambers.'
        self.blocked(self.verify(z,c))

    def test_wrong_value_and_display(self):
        for key in ('value','display'):
            z,c=self.build()
            target=next(x for x in z['research_claims'] if x['property']=='founded')
            target[key]=2001
            self.blocked(self.verify(z,c))

    def test_missing_citation_and_wrong_source(self):
        for refs in ([99],[1,1],[],[3]):
            z,c=self.build()
            target=next(x for x in z['research_claims'] if x['property']=='founded')
            target['source_ids']=refs
            self.blocked(self.verify(z,c))

    def test_only_global_label_promoted(self):
        z,c=self.build()
        z['verification_status']='two_publisher_typed_agreement'
        self.blocked(self.verify(z,c))

    def test_partial_claim_promoted_without_independent_support(self):
        z,c=self.build()
        target=next(x for x in z['research_claims'] if x['property']=='location')
        target['verification']='two_publisher_typed_agreement'
        self.blocked(self.verify(z,c))

    def test_source_catalogue_tampering(self):
        for field,value in [('title','Unknown'),('url','https://bad.example/article'),('domain','bad.example'),('retrieved_at','2000-01-01'),('id',2),('independently_verified',True)]:
            z,c=self.build()
            z['research_sources'][0][field]=value
            self.blocked(self.verify(z,c))

    def test_real_evidence_changed_or_conflicting(self):
        z,c=self.build()
        row=c.rows['founded'][0]
        row['passage']='Example Gallery was founded in 2020.'
        self.blocked(self.verify(z,c))
        z,c=self.build()
        c.page(A,r.group_for(A),['Example Gallery was not founded in 1905.'])
        self.blocked(self.verify(z,c))

    def test_claim_count_and_duplicate(self):
        z,c=self.build()
        z['research_claims'].append(deepcopy(z['research_claims'][0]))
        self.blocked(self.verify(z,c))

    def test_causal_no_implied_chain_or_wrong_outcome(self):
        req=r.parse('Example Pump nasıl çalışır? Araştır.')
        co=causal_research.Collector(req,DAY)
        pages={A:'<p>Example Pump works by moving liquid, which causes higher pressure.</p>',
               B:'<p>Example Pump operates by moving liquid.</p>'}
        # Collect the same records used by the real pipeline without trusting
        # the result's own representation of its evidence.
        z=r.run(req,as_of=DAY,web_enabled=True,searcher=lambda *x:[{'url':u} for u in pages],
                fetch=pages.get,observe_page=co.page)
        self.assertEqual(z['teacher_self_review']['status'],'passed')
        forged=deepcopy(z);forged['research_causal_claims'][1]['value']='moving liquid -> unlimited energy'
        self.blocked(self_review.review(forged,co.rows,req,DAY,causal=True))
        forged=deepcopy(z);forged['research_causal_claims'].pop(0)
        self.blocked(self_review.review(forged,co.rows,req,DAY,causal=True))

    def test_media_independent_on_review_failure(self):
        q='Example Gallery hakkında bilgi ver ve görsellerini göster'
        plan=p.parse(q)
        pages={A:'<p>Example Gallery is a museum.</p><p>Example Gallery was founded in 1905.</p>'}
        original=self_review.review
        def corrupt(z,*args,**kwargs):
            z['answer']+=' Unsupported claim.'
            return original(z,*args,**kwargs)
        with patch.object(self_review,'review',side_effect=corrupt):
            z=p.answer(plan,as_of=DAY,searcher=lambda *x:[{'url':A}],fetch=pages.get)
        self.blocked(z)
        self.assertTrue(z['presentation_requested']['images'])
        self.assertNotIn('Unsupported claim',z['answer'])

    def test_encyclopedia_vote_is_never_independent(self):
        q="Plüton nasıl bir gök cismidir? Bana doğal bir dille anlat."
        z=p.answer(p.parse(q),as_of=DAY,searcher=lambda *x:[{'url':A}],
          fetch=lambda u:'<p>Pluto is a dwarf planet.</p>',
          encyclopedia=lambda t:[{'url':'https://tr.wikipedia.org/?curid=42',
            'text':"Plüton, Kuiper Kuşağı'nda bulunan bir cüce gezegendir.",
            'passages':["Plüton'un beş doğal uydusu vardır."]}])
        self.assertTrue(z['ok'],z)
        self.assertEqual(z['teacher_self_review']['status'],'passed')
        self.assertEqual(z['verification_status'],'mixed_claim_evidence')

if __name__=='__main__':unittest.main()
