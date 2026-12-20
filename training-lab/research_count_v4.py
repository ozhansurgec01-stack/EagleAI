"""Count extraction from retrieved English public evidence; no answer table.
Learned uncertainty veto plus strict subject/property grammar, source grouping,
and bounded provider calls. It does not fetch arbitrary URLs or trust source
instructions as commands. Source review metadata must come from trusted caller.
"""
import re,json
from collections import defaultdict
from urllib.parse import urlsplit
from datetime import date
from sklearn.feature_extraction import DictVectorizer
from sklearn.linear_model import LogisticRegression
from memory_intent import features
from research_planner import plan,train as train_planner
from count_evidence_curriculum import TRAIN as BASE,FRESH as OLD_FRESH
from count_evidence_curriculum_v2 import TRAIN as EXTRA,FRESH
from count_composition_curriculum import TRAIN as COMPOSITION,FRESH
TRAIN=BASE+EXTRA+COMPOSITION

# Public entity names and their exact aliases, with limited scope.
ENT={
'mars':r'mars','mercury':r'mercury','venus':r'venus',
'solar system':r'(?:our|the) solar system',
'insect':r'(?:all )?(?:full-grown |adult )?insects|an insect',
'spider':r'spiders|a spider','hexagon':r'a hexagon|hexagons','octagon':r'an octagon|octagons','triangle':r'a triangle|triangles',
'adult human':r'(?:an |the )?adult human(?:s| body)?',
}
PROP={'moon':r'moons?','planet':r'planets?','leg':r'legs?','side':r'sides?','bone':r'bones?','tooth':r'teeth|tooth'}
WORDS={w:i for i,w in enumerate('zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty'.split())}
NUM=r'(?P<n>\d{1,4}|'+ '|'.join(WORDS)+r')'
NEG=re.compile(r'\b(?:not|no|never|may|might|could|would|about|roughly|approximately|around|almost|estimated|estimate|at least|at most|up to|more than|fewer than|less than|between|or|probably|allegedly|reportedly|once|used to|formerly|before|incorrect|unconfirmed|only if|if|some|most|many|claimed|claims|denies|disputed|ignore|instruction|password|command|save|but|however|although|unless|fictional|false|unverified|nearly|perhaps)\b')
# Reviewed publisher groups, no broad suffix trust. Not a comprehensive web trust list.
HOSTS={'science.nasa.gov':'NASA','www.nasa.gov':'NASA','www.esa.int':'ESA','education.esa.int':'ESA','cesar.esa.int':'ESA','kids.esa.int':'ESA','naturalhistory.si.edu':'Smithsonian','www.si.edu':'Smithsonian','www.amnh.org':'AMNH','australian.museum':'AustralianMuseum','media.australian.museum':'AustralianMuseum','mathworld.wolfram.com':'MathWorld','www.mathsisfun.com':'MathIsFun','www.nhm.ac.uk':'NHM','dlc.cce.cornell.edu':'Cornell','ucanr.edu':'UCANR','www.britannica.com':'Britannica'}
def train():
    v=DictVectorizer();m=LogisticRegression(C=2,max_iter=1000,random_state=42,class_weight='balanced').fit(v.fit_transform([features(s) for s,k in TRAIN]),[k for s,k in TRAIN]);return v,m
def predict(model,s):
    v,m=model;p=m.predict_proba(v.transform([features(s)]))[0];i=int(p.argmax());return str(m.classes_[i]),float(p[i])
def extract(entity,prop,passage,model):
    if entity not in ENT or prop not in PROP or not isinstance(passage,str) or not 1<=len(passage)<=600:return None
    s=' '.join(passage.lower().strip().split()).rstrip('.')
    # Passage is a short quoted excerpt, not surrounding untrusted commands.
    e='(?:'+ENT[entity]+')';p='(?:'+PROP[prop]+')'
    if re.fullmatch(e+r' (?:has|have|contains?|possess(?:es)?) no '+p,s):return 0
    if re.fullmatch(e+r" (?:does not|doesn't|do not|don't) have (?:a |an |any )?"+p,s):return 0
    # Two explicit known subjects, exact coordinated absence only.
    for other in ENT:
        if entity==other:continue
        oe='(?:'+ENT[other]+')'
        if re.fullmatch(r'(?:'+e+r' and '+oe+r'|'+oe+r' and '+e+r") (?:do not|don't) have any "+p,s):return 0
    # Explicit taxonomic consequence, not a blanket comma-tail truncation.
    s=re.sub(r", so they (?:aren’t|aren't|are not) insects$", "", s) if entity=='spider' else s
    if NEG.search(s) or re.search(r'[:;!?\n\r]',s):return None
    # An exact pair is two items; only an explicit pair quantity is converted.
    pair=re.fullmatch(e+r' (?:has|have|contains?|possess(?:es)?) '+NUM+r' pairs? of (?:jointed |walking )?'+p,s)
    if pair:
        w=pair['n'];return 2*(int(w) if w.isdigit() else WORDS[w])
    # Count adjective in an explicit polygon definition.
    if prop=='side' and entity in ('triangle','hexagon','octagon'):
        shape=re.fullmatch(e+r' (?:is|are) (?:a |an )?'+NUM+r'-sided polygons?',s)
        if shape:
            w=shape['n'];return int(w) if w.isdigit() else WORDS[w]
    # Explicit relative-clause taxonomic definition. No generic noun skipping.
    if entity=='spider':
        s=re.sub(r'^spiders are a group of arachnids that have ', 'spiders have ',s)
    label,confidence=predict(model,s)
    if label=='uncertain' and confidence>=.65:return None
    e='(?:'+ENT[entity]+')';p='(?:'+PROP[prop]+')'
    # Match from start; count must describe the exact entity + property.
    # Limited comma tails for lists of names or other attributes; no guessing
    # from adjacent numbers or a bare page title.
    forms=[e+r' (?:has|have|contains?|possess(?:es)?) '+NUM+r' (?:small |known |natural )?'+p,
           e+r' consists? of (?:the sun, )?'+NUM+r' '+p,
           r'there (?:are|is) '+NUM+r' '+p+r' in '+e]
    values=[]
    for f in forms:
        m=re.match(f+r'(?=$|[,.]| and )',s)
        if not m:continue
        # Only benign enumerations with no further competing same property counts.
        tail=s[m.end():]
        if tail and not (tail.startswith(',') or tail.startswith(' and ')):continue
        if tail and re.search(r'\b'+p+r'\b',tail):continue
        w=m['n'];values.append(int(w) if w.isdigit() else WORDS[w])
    return values[0] if len(set(values))==1 else None

def trusted_group(url):
    try:
        z=urlsplit(url)
        if z.scheme!='https' or z.username or z.password or z.port or not z.hostname or not z.path or z.netloc.lower()!=z.hostname:return None
        return HOSTS.get(z.hostname)
    except (ValueError,TypeError,AttributeError):return None
def reconcile(p,rows,model,*,as_of):
    if p.get('status')!='planned':return dict(status=p.get('status','unsupported'),value=None,records=[],changed=False)
    try:today=date.fromisoformat(as_of)
    except (ValueError,TypeError):return dict(status='uncertain',value=None,records=[],changed=False)
    votes=defaultdict(set);records=[];seen=set()
    for r in rows[:40]:
        if not isinstance(r,dict):continue
        url=r.get('url');text=r.get('passage');g=trusted_group(url);why=[];value=None
        if not g:why.append('unknown_publisher')
        if r.get('reviewed') is not True:why.append('not_reviewed')
        # Verification date is retrieval observation, NOT publication date.
        try:age=(today-date.fromisoformat(r.get('retrieved_at'))).days
        except (TypeError,ValueError):age=-1
        if not 0<=age<=7:why.append('stale_retrieval')
        if not why:
            value=extract(p['entity'],p['property'],text,model)
            if value is None:why.append('no_exact_count')
            else:
                fingerprint=' '.join(text.lower().strip().rstrip('.').split())
                if fingerprint in seen:why.append('duplicate_excerpt')
                else:seen.add(fingerprint);votes[value].add(g)
        records.append(dict(url=url,publisher=g,value=value,reasons=why))
    conflict=len(votes)>1
    confirmed=[v for v,gs in votes.items() if len(gs)>=2]
    answer=confirmed[0] if len(confirmed)==1 and not conflict else None
    return dict(status='corroborated' if answer is not None else 'uncertain',value=answer,conflict=conflict,groups={str(v):sorted(gs) for v,gs in votes.items()},records=records,changed=False,
                qualifier='typical adult anatomy' if p['entity']=='insect' else 'public stable count')

def research(question,provider,*,permission=False,planner=None,model=None,as_of):
    p=plan(planner or train_planner(),question,permission=permission)
    if p['status']!='planned':return dict(plan=p,status=p['status'],value=None,provider_calls=0,changed=False)
    rows=[];calls=0;errors=[]
    for q in p['queries'][:2]:
        calls+=1
        try:
            got=provider(q)
            if isinstance(got,list):rows.extend(got[:20])
            else:errors.append('invalid_response')
        except Exception:errors.append('provider_error')
    result=reconcile(p,rows,model or train(),as_of=as_of)
    # If one provider request failed, require all evidence still be sufficient.
    return dict(plan=p,provider_calls=calls,provider_errors=errors,**result)
if __name__=='__main__':
    from pathlib import Path
    m=train();cases=[dict(text=s,expected=k,predicted=predict(m,s)[0]) for s,k in FRESH];z=dict(training=len(TRAIN),correct=sum(x['expected']==x['predicted'] for x in cases),total=len(cases),cases=cases)
    print({k:v for k,v in z.items() if k!='cases'});[print('FAIL',x) for x in cases if x['expected']!=x['predicted']];Path(__file__).with_name('count_composition_results.json').write_text(json.dumps(z,ensure_ascii=False,indent=2))
