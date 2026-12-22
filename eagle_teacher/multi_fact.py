"""Lesson 58: bounded claim-by-claim synthesis from already fetched pages.

No new network operations, topic-specific answers, model-generated factual
prose, or automatic memory writes. Each accepted property has its own sources.
"""
from collections import defaultdict
from datetime import date
from dataclasses import replace
import re
from urllib.parse import urlsplit
from . import open_research as r, detail_facts

PURPOSES={
    'measure temperature':'sıcaklığı ölçmek','measure pressure':'basıncı ölçmek',
    'measure distance':'mesafeyi ölçmek','measure time':'zamanı ölçmek',
    'generate electricity':'elektrik üretmek','store energy':'enerjiyi depolamak',
    'store data':'verileri depolamak','transmit data':'veri iletmek',
    'transport people':'insanları taşımak','convert electrical energy into mechanical energy':'elektrik enerjisini mekanik enerjiye dönüştürmek',
}
ORDER=('definition','location','founded','opened','signed','published','released',
       'completed','discovered','invented','discoverer','orbit','moons','legs',
       'wheels','strings','keys','height_m','built','material','length_m','width_m','diameter_m','depth_m','area_m2','floors','designer','author','builder','inventor','founder')+tuple('purpose:'+v for v in PURPOSES)
LABELS=dict(definition='temel tür',location='bulunduğu yer',founded='kuruluş yılı',
            opened='açılış yılı',signed='imzalanma yılı',published='yayımlanma yılı',
            released='piyasaya çıkış yılı',completed='tamamlanma yılı',
            discovered='keşif yılı',invented='icat yılı',discoverer='keşfeden kişi',
            orbit='yörüngesinde bulunduğu cisim',moons='bildirilen uydu sayısı',
            legs='bacak sayısı',wheels='tekerlek sayısı',strings='tel sayısı',keys='tuş sayısı',height_m='yükseklik (metre)',built='inşa yılı',material='yapı malzemesi')
LABELS.update({k:v[3] for k,v in detail_facts.MEASURES.items() if k!='height_m'})
LABELS.update({k:v[3] for k,v in detail_facts.ROLES.items()})
LABELS['floors']='kat sayısı'
MAX_CLAIMS=8
LABELS.update({'purpose:'+k:'kullanım amacı ('+v+')' for k,v in PURPOSES.items()})
NUMBERS=dict(zip(('zero','one','two','three','four','five','six','seven','eight',
                  'nine','ten','eleven','twelve'),range(13)))
COUNT_WORDS='|'.join(NUMBERS)
CLASSES='|'.join(re.escape(x) for x in sorted(r.CLASSES,key=len,reverse=True))


def _name(passage, phrase):
    display=r._original_phrase(passage,phrase)
    if not r._subject(phrase) or not any(c.isupper() for c in display):
        return None
    return r._identity(phrase),display


def _additional(request,passage,as_of):
    """Exact subject-led relations, no pronoun or loose co-occurrence inference."""
    s=r._sentence(passage)
    if not 10<=len(passage)<=400 or r.BAD.search(s):
        return []
    negative=False
    for a,b in ((' was not ',' was '),(' is not ',' is '),(' does not orbit ',' orbits '),
                (' does not have ',' has ')):
        if a in s:
            s=s.replace(a,b,1);negative=True;break
    if r.UNCERTAIN.search(s):
        return []
    lead=r'(?:the )?'+re.escape(request.subject)
    # Drop only a language-name/pronunciation parenthesis at the exact
    # subject boundary; retain the untouched passage for source auditing.
    s=re.sub(r'^('+lead+r') \((?:fransizca|ingilizce|almanca|italyanca|ispanyolca|latince|arapca|yunanca): [^()]{1,160}\),?',r'\1,',s,count=1)
    found=[]
    def add(field,value,display):
        found.append((field,value,display,not negative))
    # Compound class+location sentence: both fields remain attached to the
    # original, unmodified publisher excerpt and its independence fingerprint.
    m=re.fullmatch(lead+r' is (?:an? |the )?(?:(?:iron|wrought-iron|steel|stone|wooden|lattice|historic|historical|public|traditional) ){0,3}('+CLASSES+r') (?:in|located in) (?:the )?([a-z]+(?:[ -][a-z]+){0,5})',s)
    if m:
        # Negating the entire compound does not entail negation of either
        # component alone; only positive compound sentences are admitted.
        if negative:return []
        place=_name(passage,m[2])
        if place:
            value=r.CLASSES[m[1]]
            add('definition',value,value);add('location',*place)
    m=re.fullmatch(lead+r' (?:was )?(discovered|invented) in ([1-9][0-9]{2,3})(?: by ([a-z]+(?:[ -][a-z]+){1,5}))?',s)
    if m:
        year=int(m[2])
        if 100<=year<=date.fromisoformat(as_of).year:
            # Do not derive individual denials from a negative compound.
            if not negative or not m[3]:add(m[1],year,year)
            name=_name(passage,m[3]) if m[3] and not negative else None
            if name and m[1]=='discovered':add('discoverer',*name)
    m=re.fullmatch(lead+r' orbits (?:the )?([a-z]+(?:[ -][a-z]+){0,5})',s)
    if m:
        name=_name(passage,m[1])
        if name:add('orbit',*name)
    m=re.fullmatch(lead+r' has (\d{1,4}|'+COUNT_WORDS+r') (?:known )?(moons|legs|wheels|strings|keys)',s)
    if m:
        value=NUMBERS[m[1]] if m[1] in NUMBERS else int(m[1])
        add(m[2],value,value)
    m=re.fullmatch(lead+r' (?:is|stands) ([1-9][0-9]{0,3}) (?:meters|metres) tall',s)
    if not m:m=re.fullmatch(lead+r',? ([1-9][0-9]{0,3}) metre yuksekligindedir',s)
    if m:add('height_m',int(m[1]),int(m[1]))
    m=re.fullmatch(lead+r' was built in ([1-9][0-9]{2,3})',s)
    if not m:m=re.fullmatch(lead+r",? ([1-9][0-9]{2,3})(?: yilinda|'(?:da|de|ta|te)) (?:insa edildi|insa edilmistir)",s)
    if m and int(m[1])<=date.fromisoformat(as_of).year:add('built',int(m[1]),int(m[1]))
    # Purposes are independent, non-exclusive predicates. Two different
    # uses can both be true; an exact denial conflicts only with its use.
    m=re.fullmatch(lead+r' is used to ('+'|'.join(re.escape(x) for x in PURPOSES)+r')',s)
    if m:add('purpose:'+m[1],PURPOSES[m[1]],PURPOSES[m[1]])
    # Direct Turkish classification, using only generic class vocabulary.
    types={r._clean(v):v for v in r.CLASSES.values()}
    m=re.fullmatch(lead+r',? (?:bir )?('+'|'.join(re.escape(x) for x in sorted(types,key=len,reverse=True))+r')(?:dir|dur|tir|tur)',s)
    if m:add('definition',types[m[1]],types[m[1]])
    # Strict subject-linked Turkish compound and factual count statements.
    m=re.fullmatch(lead+r",? ([a-z]+(?:[ -][a-z]+){0,5})'(?:nda|nde|da|de|ta|te) bulunan (?:(?:demir|celik|tas|ahsap|tarihi) )?(?:bir )?("+
                   '|'.join(re.escape(x) for x in sorted(types,key=len,reverse=True))+r')(?:dir|dur|tir|tur)',s)
    if m and not negative:
        place=_name(passage,m[1])
        if place:add('location',*place);add('definition',types[m[2]],types[m[2]])
    # Encyclopedic Turkish nominal clauses: the complete subject-bound
    # place and class are explicit even when the copula is omitted. Keep
    # the vocabulary generic and bounded, reject all other modifiers.
    type_pattern='|'.join(re.escape(x) for x in sorted(types,key=len,reverse=True))
    place_pattern=r'[a-z]+(?:[ -][a-z]+){0,5}'
    modifier=r'(?:insanlik|tarihi|tarih|sanat|kultur|bilim|teknoloji|ve|demir|celik|tas|ahsap|dogal|ulusal|uluslararasi|arkeoloji|etnografya)'
    category=r'(?:bir )?(?P<mods>(?:'+modifier+r',? ){0,7})(?P<kind>'+type_pattern+r')(?:si|su)?(?:dir|dur|tir|tur)?'
    compound=re.fullmatch(lead+r",? (?P<place>"+place_pattern+r")'(?:daki|deki|taki|teki) "+category,s)
    if not compound:
        compound=re.fullmatch(lead+r",? (?:"+place_pattern+r"'(?:nin|in|un|nun) )?(?P<place>"+place_pattern+r") (?:sehrinde|kentinde|ilinde|ilcesinde) bulunan "+category,s)
    if compound and not negative:
        place=_name(passage,compound['place'])
        if place:
            add('location',*place);add('definition',types[compound['kind']],types[compound['kind']])
            materials={'demir':'demir','celik':'çelik','tas':'taş','ahsap':'ahşap'}
            mods=compound['mods'].strip().split()
            if len(mods)==1 and mods[0] in materials:
                add('material',materials[mods[0]],materials[mods[0]])
    m=re.fullmatch(lead+r",? ([1-9][0-9]{2,3})(?: yilinda|'(?:da|de|ta|te)) (?:([a-z]+(?:[ -][a-z]+){1,5}) tarafindan )?(kesfedildi|kesfedilmistir|icat edildi|icat edilmistir)",s)
    if m and 100<=int(m[1])<=date.fromisoformat(as_of).year:
        add('discovered' if m[3].startswith('kesfedil') else 'invented',int(m[1]),int(m[1]))
        person=_name(passage,m[2]) if m[2] else None
        if person and m[3].startswith('kesfedil'):add('discoverer',*person)
    numbers={'sifir':0,'bir':1,'iki':2,'uc':3,'dort':4,'bes':5,'alti':6,'yedi':7,'sekiz':8,'dokuz':9,'on':10}
    nouns={'uydusu':'moons','bacagi':'legs','tekerlegi':'wheels','teli':'strings','tusu':'keys'}
    m=re.fullmatch(lead+r"'(?:in|nin|un|nun) (?:bilinen )?(\d{1,4}|"+'|'.join(numbers)+r') (?:dogal )?('+'|'.join(nouns)+r') (?:vardir|var|bulunmaktadir)',s)
    if m:
        value=numbers[m[1]] if m[1] in numbers else int(m[1])
        add(nouns[m[2]],value,value)
    return found


def facts(request,passage,as_of):
    found=[]
    for field in ORDER:
        if field not in r.FIELDS:continue
        typed=replace(request,kind=field,related='',related_label='')
        v=r.extract(typed,passage,as_of)
        positive=v is not None
        if not positive:v=r.extract_denial(typed,passage,as_of)
        if v:found.append((field,*v,positive))
    for req in r.lookup_requests(request):
        found.extend(_additional(req,passage,as_of))
        found.extend(detail_facts.extract(req,passage))
    return list(dict.fromkeys(found))


class Collector:
    def __init__(self,request,as_of,*,detailed=False,brief=False):
        self.request=request;self.as_of=as_of
        self.claim_limit=MAX_CLAIMS if detailed else 3 if brief else 5
        self.rows=defaultdict(list);self.seen=set();self.per_value=defaultdict(int)

    def page(self,url,group,passages):
        if group!=r.group_for(url):return
        self._collect(self.request,url,group,passages,False)

    def encyclopedia_page(self,topic,url,passages):
        # Exact-title adapter already checked title/redirect/disambiguation.
        # This source never supplies an independent corroboration vote.
        if not re.fullmatch(r'https://tr\.wikipedia\.org/\?curid=[1-9][0-9]*',url):return
        subject=r._clean(topic)
        if not r._subject(subject):return
        request=replace(self.request,subject=subject,label=topic)
        self._collect(request,url,'Türkçe Vikipedi',passages,True)

    def _collect(self,request,url,group,passages,reference_only):
        for passage in passages[:1000]:
            # Bounded collection; no snippets, titles, or client history.
            if not isinstance(passage,str) or not r.relevant(request,passage):continue
            for field,value,display,positive in facts(request,passage,self.as_of):
                fingerprint=r._identity(passage)
                key=(field,value,group,url,fingerprint,positive)
                count_key=(field,value,group,positive)
                if key in self.seen or self.per_value[count_key]>=2:continue
                self.seen.add(key);self.per_value[count_key]+=1
                self.rows[field].append(dict(value=value,display=display,group=group,url=url,
                    date=self.as_of,passage=passage,fingerprint=fingerprint,positive=positive,reference_only=reference_only))

    def focus_state(self):
        return r.reconcile(self.rows.get(self.request.focus,[]))[0]

    def focus_groups(self):
        return {row['group'] for row in self.rows.get(self.request.focus,[])
                if row['positive'] and not row['reference_only']}

    def apply(self,result,topic):
        if result['teacher_open_research']['status'] in ('conflict','invalid_date','disabled'):
            return result
        claims=[];conflicts=[]
        for field in ORDER:
            rows=self.rows.get(field,[])
            status,value,selected=r.reconcile(rows)
            if status=='conflict':
                conflicts.append(field);continue
            # Encyclopedia is an attributed candidate, never an extra vote.
            status,value,selected=r.reconcile([x for x in rows if not x['reference_only']])
            if status=='insufficient':
                first=next((x for x in rows if x['positive']),None)
                if not first:continue
                selected=[first];value=first['value']
            claims.append((field,value,selected[0]['display'],status,selected))
        report=result['teacher_open_research']
        if 'definition' in conflicts:
            line='Kaynaklar temel sınıflandırmada çelişiyor. Kesin bir tanıtım oluşturmadım.'
            report.update(status='conflict',synthesis_conflicts=conflicts)
            result.update(ok=False,answer=line,error=line,teacher_failure_reason='open_conflict',
                          verification_status='unverified',research_status='teacher_open_research',research_sources=[])
            result.pop('research_claims',None);result.pop('research_inferences',None);result.pop('teacher_self_review',None)
            return result
        focus=self.request.focus
        if focus:
            claims=[c for c in claims if c[0]==focus]
            if not claims:
                conflict=focus in conflicts
                line=(f'{topic} için {LABELS[focus]} konusunda kaynaklar çelişiyor.' if conflict else
                      f'{topic} için {LABELS[focus]} bilgisini araştırdım, ancak doğrudan destekleyen bir kaynak metni bulamadım.')
                report.pop('value',None)
                report.update(status='conflict' if conflict else 'insufficient',synthesis_conflicts=conflicts,property=focus)
                result.update(ok=False,answer=line,error=line,teacher_failure_reason='open_conflict' if conflict else 'open_insufficient',
                              verification_status='unverified',research_status='teacher_open_research',research_sources=[])
                for key in ('research_claims','research_inferences','teacher_self_review'):result.pop(key,None)
                return result
        # Preserve Lesson 56 one-fact response and exact property routes.
        # If a supplementary field conflicts, explicitly note the omission.
        if len(claims)<2 and not focus:
            if conflicts:
                report['synthesis_conflicts']=conflicts
                line=' Çelişen ek alanları açıklamaya katmadım: '+', '.join(LABELS[f] for f in conflicts)+'.'
                result['answer']+=line
                if not result['ok']:result['error']=result['answer']
            return result
        # Render up to five (or eight for detailed questions) attributed claims. Put the class
        # first; prefer corroborated facts over one-publisher additions.
        claims.sort(key=lambda c:(c[0]!='definition',c[3]!='corroborated',ORDER.index(c[0])))
        claims=claims[:self.claim_limit]
        sources=[];source_ids={};structured=[]
        for field,value,display,status,selected in claims:
            ids=[]
            for row in selected:
                url=row['url']
                if url not in source_ids:
                    source_ids[url]=len(sources)+1
                    sources.append(dict(id=source_ids[url],title=row['group'],url=url,
                        domain=urlsplit(url).hostname,retrieved_at=self.as_of,
                        source_type='exact_title_encyclopedia' if row['reference_only'] else 'live_publisher_policy',independently_verified=False))
                if source_ids[url] not in ids:ids.append(source_ids[url])
            structured.append(dict(property=field,value=value,display=display,
                verification='two_publisher_typed_agreement' if status=='corroborated' else 'source_reported_unverified',
                source_ids=ids))
        all_verified=all(c[3]=='corroborated' for c in claims)
        from .narrative import compose
        from .derived_research import derive
        deductions=derive(structured,conflicts)
        result.update(ok=True,answer=compose(topic,structured,sources,conflicts,LABELS,focus=focus),research_sources=sources,
            research_status='teacher_open_typed_corroboration' if all_verified else 'partial',
            verification_status='two_publisher_typed_agreement' if all_verified else 'mixed_claim_evidence',
            research_claims=structured)
        if deductions:result['research_inferences']=deductions
        else:result.pop('research_inferences',None)
        result.pop('error',None);result.pop('teacher_failure_reason',None)
        if focus:report.update(property=focus,value=structured[0]['value'])
        report.update(status='corroborated' if all_verified else 'partial',
                      synthesis_claim_count=len(structured),synthesis_conflicts=conflicts)
        from .self_review import review
        return review(result,self.rows,self.request,self.as_of,topic=topic)


def render(topic,field,value,first=False):
    # Ordinary language equivalents, not subject-to-answer knowledge.
    value={'Sun':'Güneş','Earth':'Dünya','Moon':'Ay','Kuiper Belt':'Kuiper Kuşağı'}.get(value,value)
    lead=topic+', ' if first else ''
    if field=='definition':
        # Turkish nominal predicate morphology; applies to class vocabulary,
        # not subject facts or source-specific rewrites.
        noun=str(value)
        vowels=[c for c in noun.lower() if c in 'aeıioöuü']
        harmony={'a':'ı','ı':'ı','e':'i','i':'i','o':'u','u':'u','ö':'ü','ü':'ü'}
        suffix=('t' if noun[-1:].lower() in 'fstkçşhp' else 'd')+harmony.get(vowels[-1] if vowels else 'i','i')+'r'
        return f'{topic} bir {noun}{suffix}.'
    if field=='location':return f'{topic} için belirtilen yer {value}.' if first else f'Bulunduğu yer {value}.'
    if field=='orbit':return f'{lead}{value} çevresinde yörüngede bulunur.'
    if field.startswith('purpose:'):return f'{lead}{str(value) if first else str(value).capitalize()} için kullanılır.'
    if field=='discoverer':return f'{lead}keşfeden kişi olarak {value} belirtiliyor.' if first else f'Keşfeden kişi olarak {value} belirtiliyor.'
    verbs={'founded':'kuruldu','opened':'açıldı','signed':'imzalandı','published':'yayımlandı',
           'released':'piyasaya çıktı','completed':'tamamlandı','discovered':'keşfedildi','invented':'icat edildi','built':'inşa edildi'}
    if field=='material':
        inflected={'demir':'demirden','çelik':'çelikten','taş':'taştan','ahşap':'ahşaptan'}.get(str(value))
        return (f'{topic} ' if first else '')+((inflected.capitalize() if not first else inflected)+' yapılmıştır.' if inflected else f'Yapı malzemesi {value}.')
    if field=='height_m':return f'Yüksekliği {value} metre.' if not first else f'{topic} için bildirilen yükseklik {value} metre.'
    if field=='moons':return f'{topic} için {value} uydu bildiriliyor.' if first else f'{value} uydusu bulunuyor.'
    if field in verbs:return f'{lead}{value} yılında {verbs[field]}.'
    return f'{topic} için {LABELS[field]} {value}.' if first else f'{LABELS[field].capitalize()} {value}.'
