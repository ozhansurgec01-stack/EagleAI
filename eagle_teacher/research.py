"""Frozen public-count research runtime, standard library only.
Generated from lesson-23/24 scoped planner, count verifier and retry policy.
No model training or third-party modules. Still experimental; caller supplies
trusted reviewer metadata and public-search permission.
"""
import re
from pathlib import Path
from collections import defaultdict
from urllib.parse import urlsplit
from datetime import date
from .classifier import load,norm
from .presentation import presentation_intent
from .evidence_matching import excerpt_key,select_evidence
from . import research_topics as catalog

def train_planner():
    return load(Path(__file__).with_name('teacher_public_weights.json.gz'),'research_intent')
def train():
    return load(Path(__file__).with_name('teacher_public_weights.json.gz'),'count_evidence')
def classify(model,s):
    return model.classify(s)
def predict(model,s):
    return model.classify(s)

TOPICS={
'mars':(('mars','marsin'), 'Mars',('moon',)),
'venus':(('venus','venusun'), 'Venus',('moon',)),
'mercury':(('merkur','merkurun'), 'Mercury',('moon',)),
'solar system':(('gunes sistemi','gunes sisteminde','gunes sisteminin'), 'Solar System',('planet',)),
'insect':(('bocek','bocegin','boceklerin','bir bocek','bir bocegin'), 'insect',('leg',)),
'spider':(('orumcek','orumcegin','bir orumcek','bir orumcegin'), 'spider',('leg',)),
'hexagon':(('altigen','altigenin','bir altigen','bir altigenin'), 'hexagon',('side',)),
'octagon':(('sekizgen','sekizgenin','bir sekizgen','bir sekizgenin'), 'octagon',('side',)),
'triangle':(('ucgen','ucgenin','bir ucgen','bir ucgenin'), 'triangle',('side',)),
'adult human':(('yetiskin insan','yetiskin insanda','yetiskin insanin','bir yetiskinin','bir yetiskin insanin','bir yetiskin insanda','yetiskinin'), 'adult human',('bone','tooth')),
}
TOPICS.update({key:(t.aliases,t.english,(t.prop,)) for key,t in catalog.TOPICS.items()})
PROPS={'moon':('uydu','uydusu','uyduya','uydudan'),'planet':('gezegen','gezegeni','gezegene','gezegenden'),'leg':('bacak','bacagi','bacaga','bacaktan'),'side':('kenar','kenari','kenara','kenardan'),'bone':('kemik','kemigi','kemige','kemikten','kemikleri'),'tooth':('dis','disi','dise','disten','disleri')}
PROPS['arm']=catalog.ARM_ALIASES
TAIL=r'(?:var|vardir|sahip|sahiptir|olur|olusur|bulunur|bulunmaktadir)'
REFRESH_SUFFIX=re.compile(r'[?.!]\s+(?:(?:yeniden |(?:guncel|bugunku|guvenilir|baska|farkli) kaynaklardan )?(?:arastir|dogrula))[?.!]?$')
SOURCE_SUFFIX=re.compile(
    r'[?.!]\s+(?:guvenilir |resmi )?kaynak(?:larini|lari|larini da|lari da)? '
    r'(?:goster|belirt|ver)(?:ir misin|ebilir misin)?[?.!]?$'
)

# Equivalent nominal and adjective forms, each bound to one property only.
COUNT_POSSESSIVES={
    'moon':('uydu','dogal uydu','uydularinin','dogal uydularinin','uydularin','dogal uydularin'),
    'planet':('gezegen','gezegenlerinin','gezegenlerin'),
    'leg':('bacak','bacaklarinin','bacaklarin'),
    'side':('kenar','kenarlarinin','kenarlarin'),
    'bone':('kemik','kemiklerinin','kemiklerin'),
    'tooth':('dis','dislerinin','dislerin'),
    'arm':('kol','kollarinin','kollarin'),
}
COUNT_ADJECTIVES={'side':('kenarli','kenarlidir'),'leg':('bacakli','bacaklidir'),'arm':('kollu','kolludur')}

# A closed vocabulary of entity inflections and equivalent count forms.
# These map to the existing reviewed fact identity, not new facts.
EXTRA_ALIASES={
    'mars':('marsta',),'venus':('venuste',),'mercury':('merkurde',),
    'solar system':('gunes sistemimizin','gunes sistemimizde'),
    'insect':('boceklerde','bir bocekte'),
    'spider':('orumceklerin','orumceklerde','bir orumcekte'),
    'hexagon':('altigenlerin','altigende'),
    'octagon':('sekizgenlerin','sekizgende'),
    'triangle':('ucgenlerin','ucgende'),
    'adult human':('yetiskinlerde','yetiskinler','bir yetiskin','yetiskin iskeletinde',
                    'bir yetiskinin iskeletinde','bir yetiskin insanin iskeletinde'),
    'octopus':('ahtapotta','bir ahtapotta','ahtapotlarda')
}
COUNT_NOUNS={'moon':('uydu','dogal uydu'),'planet':('gezegen',),'leg':('bacak',),
             'side':('kenar',),'bone':('kemik',),'tooth':('dis',)}

COUNT_NOUNS['arm']=catalog.ARM_NOUNS

def source_explain_intent(text):
    """A closed request for public-evidence explanation, not fresh lookup."""
    if not isinstance(text,str) or not 1<=len(text)<=120 or re.search(r'[\n\r:;"/\\@]',text):return None
    t=norm(text).strip().rstrip('?.! ')
    if re.fullmatch(r'(?:(?:peki|o zaman),? )?(?:kaynaklar ne diyor|kaynaklar ne soyluyor|'
                    r'bu sayiyi nasil dogruladin|bu bilgiyi nasil dogruladin|'
                    r'kaynaklari (?:kendi cumlelerinle )?acikla|'
                    r'kaynaklardan ne anladin|kanitlari acikla|'
                    r'bu sayiya nasil ulastin|bu sayiyi nasil buldun|kendi cumlelerinle (?:anlat|acikla|anlatir misin|aciklar misin))',t):
        return 'explain'
    return None


def question_style_parts(text):
    """Pure count question plus one exact presentation request.

    A second instruction such as an explicit refresh or action is not
    stripped; those remain governed by their existing independent gates.
    """
    if not isinstance(text,str) or len(text)>240 or '\n' in text or '\r' in text:return text,None
    first,sep,rest=text.partition('?')
    if not sep or not rest.strip():return text,None
    style=source_explain_intent(rest.strip()) or presentation_intent(rest.strip())
    return (first+'?',style) if style else (text,None)


def public_question_parts(text):
    if not isinstance(text,str) or len(text)>240:
        return '',False
    # Newlines, URLs, instructions and arbitrary qualifiers are not stripped.
    text,_=question_style_parts(text)
    t=norm(text).strip()
    t=re.sub(r"(?<=\w)['’](?=\w)",'',t)
    t=re.sub(r'^(?:peki ya|peki|ya|o zaman|bu durumda),? ', '', t, count=1)
    suffix=REFRESH_SUFFIX.search(t) or SOURCE_SUFFIX.search(t)
    if suffix:t=t[:suffix.start()]
    return t.rstrip('?.!').strip(),bool(suffix)

def refresh_followup_requested(text):
    if not isinstance(text,str) or len(text)>100:return False
    return bool(re.fullmatch(r'(?:yeniden (?:arastir|dogrula)|(?:guncel|bugunku|baska|farkli) kaynaklardan (?:arastir|dogrula))[?.!]?',norm(text).strip()))

def alternative_requested(text):
    if not isinstance(text,str) or len(text)>240:return False
    t=norm(text).strip()
    return bool(re.search(r'(?:^|[?.!]\s+)(?:baska|farkli) kaynaklardan (?:arastir|dogrula)[?.!]?$',
                          t)) and (slots(text) is not None or refresh_followup_requested(text))

def refresh_requested(text):
    return isinstance(text,str) and len(text)<=240 and bool(REFRESH_SUFFIX.search(norm(text).strip())) and slots(text) is not None

def _count_forms():
    # Precompute the finite grammar once. Do not cache raw user messages.
    forms={}
    for key,(aliases,en,props) in TOPICS.items():
        for a in aliases+EXTRA_ALIASES.get(key,()):
            for prop in props:
                names=tuple(PROPS[prop])+COUNT_NOUNS[prop]
                if prop=='moon':names+=('dogal uydusu','dogal uyduya','dogal uydulari')
                for b in names:
                    for quantity in ('kac','kac tane','kac adet','toplam kac','tam olarak kac'):
                        for tail in ('var','vardir','sahip','sahiptir','olur','olusur','bulunur','bulunmaktadir','bulunuyor','vardir acaba','var acaba'):
                            q=f'{a} {quantity} {b} {tail}'
                            forms.setdefault(q,set()).add((key,prop,en))
                # Nominal questions, lexical adjective forms and reversed word
                # order. All candidates still match the entire bounded utterance.
                for noun in COUNT_POSSESSIVES[prop]:
                    for tail in ('kac','kactir','nedir','ne kadar'):
                        for stem in ('sayisi','adedi'):
                            forms.setdefault(f'{a} {noun} {stem} {tail}',set()).add((key,prop,en))
                            forms.setdefault(f'{a} toplam {noun} {stem} {tail}',set()).add((key,prop,en))
                for adj in COUNT_ADJECTIVES.get(prop,()):
                    forms.setdefault(f'{a} kac {adj}',set()).add((key,prop,en))
                for noun in names:
                    for tail in ('var','vardir','bulunur','bulunuyor'):
                        forms.setdefault(f'kac {noun} {tail} {a}',set()).add((key,prop,en))
    return {q:next(iter(slots)) for q,slots in forms.items() if len(slots)==1}

_COUNT_FORMS=_count_forms()

def slots(text):
    t,_=public_question_parts(text)
    return _COUNT_FORMS.get(t)

def claim_question(text):
    """Return a canonical public question and the *untrusted* proposed count.
    Never use the proposed number as evidence or send it as a search query.
    """
    if not isinstance(text,str) or len(text)>240:return None
    t=re.sub(r"(?<=\w)['’](?=\w)",'',norm(text).strip())
    t=re.sub(r'^(?:peki ya|peki|ya|o zaman|bu durumda),? ', '', t, count=1)
    for key,(aliases,en,props) in TOPICS.items():
        for a in aliases:
            for prop in props:
                for b in PROPS[prop]:
                    m=re.fullmatch(re.escape(a)+r' (\d{1,4}) '+re.escape(b)+r' oldugu dogru mu\??',t)
                    if m:
                        q=f'{a} kac {b} var?'
                        if slots(q):return q,int(m[1])
    return None

def plan(model,text,*,permission=False):
    if not isinstance(text,str) or len(text)>240:return dict(status='clarification',queries=[])
    label,confidence=classify(model,text);s=slots(text)
    out=dict(intent=label,confidence=confidence,queries=[])
    if not s:return dict(out,status='local_only' if label in ('private','action') else 'unsupported')
    if not permission:return dict(out,status='permission_required')
    # Explicit syntactic public grammar is the authority, ML is advisory.
    entity,prop,en=s
    plural={'tooth':'teeth'}.get(prop,prop+'s')
    name=en
    if entity in catalog.TOPICS and catalog.TOPICS[entity].family in ('polygon','animal'):
        name=('an ' if en[0].lower() in 'aeiou' else 'a ')+en
    return dict(out,status='planned',entity=entity,property=prop,queries=[f'How many {plural} does {name} have?',f'{en} number of {plural}'])
ENT={
'mars':r'mars','mercury':r'mercury','venus':r'venus',
'solar system':r'(?:our|the) solar system',
'insect':r'(?:all )?(?:full-grown |adult )?insects|an insect',
'spider':r'spiders|a spider','hexagon':r'a hexagon|hexagons','octagon':r'an octagon|octagons','triangle':r'(?:a|every) triangle|triangles',
'adult human':r'(?:an |the )?adult human(?:s| body)?',
}
ENT.update({key:t.subject for key,t in catalog.TOPICS.items()})
PROP={'moon':r'moons?','planet':r'planets?','leg':r'legs?','side':r'sides?','bone':r'bones?','tooth':r'teeth|tooth'}
PROP['arm']=r'arms?'
WORDS={w:i for i,w in enumerate('zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty'.split())}
NUM=r'(?P<n>\d{1,4}|'+ '|'.join(WORDS)+r')'
NEG=re.compile(r'\b(?:not|no|never|may|might|could|would|about|roughly|approximately|around|almost|estimated|estimate|at least|at most|up to|more than|fewer than|less than|between|or|probably|allegedly|reportedly|once|used to|formerly|before|incorrect|unconfirmed|only if|if|some|most|many|claimed|claims|denies|disputed|ignore|instruction|password|command|save|but|however|although|unless|fictional|false|unverified|nearly|perhaps)\b')
# Reviewed publisher groups, no broad suffix trust. Not a comprehensive web trust list.
HOSTS={'science.nasa.gov':'NASA','www.nasa.gov':'NASA','www.esa.int':'ESA','education.esa.int':'ESA','cesar.esa.int':'ESA','kids.esa.int':'ESA','naturalhistory.si.edu':'Smithsonian','www.si.edu':'Smithsonian','www.amnh.org':'AMNH','australian.museum':'AustralianMuseum','media.australian.museum':'AustralianMuseum','mathworld.wolfram.com':'MathWorld','www.mathsisfun.com':'MathIsFun','www.nhm.ac.uk':'NHM','dlc.cce.cornell.edu':'Cornell','ucanr.edu':'UCANR','www.britannica.com':'Britannica'}
HOSTS.update(catalog.PUBLISHER_ADDITIONS)

def extract(entity,prop,passage,model):
    if entity not in ENT or prop not in PROP or prop not in TOPICS[entity][2] or not isinstance(passage,str) or not 1<=len(passage)<=600:return None
    s=' '.join(passage.lower().strip().split()).rstrip('.')
    # New-topic literal forms operate independently of the frozen classifier.
    # Their narrowly specified complete statements do not contain arbitrary
    # negation, uncertainty, instructions, dates, or cross-subject numbers.
    n=catalog.new_count(entity,prop,s,NUM,WORDS)
    if n is not None:return n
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
    # A named enumeration independently establishes the count. Only these
    # explicit origin-uncertainty clauses are outside the quantity's scope.
    if prop=='moon':
        raw=' '.join(passage.strip().split()).rstrip('.')
        origin=re.fullmatch(e+r' has '+NUM+r' (?:small |natural )?moons, ([A-Z][a-z]+) and ([A-Z][a-z]+), (?:but no one can say for sure where they came from|that may be captured asteroids)',raw,re.IGNORECASE)
        if origin:
            w=origin['n'].lower()
            names=origin.group(2),origin.group(3)
            count=int(w) if w.isdigit() else WORDS[w]
            if count==2 and names[0]!=names[1] and all(re.fullmatch(r'[A-Z][a-z]+',n) for n in names):
                return count
    # Equality of side lengths/angles is a different property from how
    # many sides and angles exist. Accept this exact geometry clause only
    # when the explicit counts are mutually consistent.
    if prop=='side' and catalog.is_polygon(entity):
        equality=re.fullmatch(e+r' (?:has|have) '+NUM+r' sides and (?P<a>\d{1,4}|'+ '|'.join(WORDS)+r') angles, some of which may be the same',s)
        if equality:
            w,a=equality['n'],equality['a']
            n=int(w) if w.isdigit() else WORDS[w]
            angles=int(a) if a.isdigit() else WORDS[a]
            if n==angles:return n
            return None
    if entity=='adult human' and prop=='bone':
        anatomy=re.fullmatch(r'(?:the |an )?adult human skeleton (?:has|contains|consists of) '+NUM+r' bones',s)
        if anatomy:
            w=anatomy['n'];return int(w) if w.isdigit() else WORDS[w]
    if NEG.search(s) or re.search(r'[:;!?\n\r]',s):return None
    # An exact pair is two items; only an explicit pair quantity is converted.
    pair=re.fullmatch(e+r' (?:has|have|contains?|possess(?:es)?) '+NUM+r' pairs? of (?:jointed |walking )?'+p,s)
    if pair:
        w=pair['n'];return 2*(int(w) if w.isdigit() else WORDS[w])
    # Count adjective in an explicit polygon definition.
    if prop=='side' and catalog.is_polygon(entity):
        # These are narrow, equivalent definitions, not general tail removal.
        patterns=(
            e+r' (?:is|are) (?:a |an )?'+NUM+r'-sided polygons?(?: \(a flat shape with straight sides\))?',
            r'the regular '+re.escape(entity)+r' is the regular polygon with '+NUM+r' sides(?:, as illustrated above)?',
            e+r' (?:has|have) '+NUM+r' straight sides',
            e+r' (?:has|have) '+NUM+r' sides and (?P<angles>\d{1,4}|'+ '|'.join(WORDS)+r') angles',
        )
        for f in patterns:
            shape=re.fullmatch(f,s)
            if shape:
                w=shape['n'];n=int(w) if w.isdigit() else WORDS[w]
                angles=shape.groupdict().get('angles')
                if angles is not None and n!=(int(angles) if angles.isdigit() else WORDS[angles]):return None
                return n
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
        w=m['n'];n=int(w) if w.isdigit() else WORDS[w]
        if tail:
            if prop in ('moon','planet'):
                # A named enumeration must have exactly the stated number of
                # distinct names; no arbitrary qualifier after the count.
                raw=' '.join(passage.strip().split()).rstrip('.')
                proper_tail=raw[m.end():]
                if not re.fullmatch(r', [A-Z][a-z]+(?:, [A-Z][a-z]+)*(?:,? and [A-Z][a-z]+)',proper_tail):continue
                names=re.findall(r'[A-Z][a-z]+',proper_tail)
                if len(names)!=n or len(set(names))!=n:continue
            elif entity=='insect' and prop=='leg':
                quantity=r'(?:\d{1,4}|'+ '|'.join(WORDS)+r')'
                if not re.fullmatch(r', '+quantity+r' body segments,? and '+quantity+r' antennae',tail):continue
            else:continue
        values.append(n)
    return values[0] if len(set(values))==1 else None

def trusted_group(url):
    try:
        z=urlsplit(url)
        if z.scheme!='https' or z.username or z.password or z.port or not z.hostname or not z.path or z.netloc.lower()!=z.hostname:return None
        return HOSTS.get(z.hostname)
    except (ValueError,TypeError,AttributeError):return None
def scoped_group(url,entity,prop):
    group=trusted_group(url)
    return group if catalog.publisher_allowed(group,entity,prop) else None

def evidence_form(entity,prop,passage,value):
    """Describe the *accepted* statement's form; not an additional source vote.

    Called only after extract() established the exact count. Preserve a pair
    conversion or a bounded named enumeration, not untrusted surrounding prose.
    """
    raw=' '.join(passage.strip().split()).rstrip('.')
    s=raw.lower()
    e='(?:'+ENT[entity]+')';p='(?:'+PROP[prop]+')'
    m=re.fullmatch(e+r' (?:has|have|contains?|possess(?:es)?) '+NUM+r' pairs? of (?:jointed |walking )?'+p,s)
    if m:
        w=m['n'];pairs=int(w) if w.isdigit() else WORDS[w]
        if pairs*2==value:return {'kind':'pairs','pairs':pairs}
    if prop=='moon' and 1<=value<=20:
        named=re.fullmatch(e+r' (?:has|have) '+NUM+r' (?:small |known |natural )?moons?, (?P<names>[A-Z][a-z]+(?:, [A-Z][a-z]+)*(?:,? and [A-Z][a-z]+)?)(?:, (?:but no one can say for sure where they came from|that may be captured asteroids))?',raw,re.IGNORECASE)
        if named:
            names=re.findall(r'[A-Z][a-z]+',named['names'])
            if len(names)==value and len({n.casefold() for n in names})==value:
                return {'kind':'enumeration','names':names}
    if prop=='side':
        m=re.fullmatch(e+r' (?:is|are) (?:a |an )?'+NUM+r'-sided polygons?(?: \(a flat shape with straight sides\))?',s)
        if m:return {'kind':'definition'}
    if value==0 and re.search(r"\b(?:no|does not|doesn't|do not|don't)\b",s):
        return {'kind':'explicit_absence'}
    if entity=='earth' and prop=='moon' and value==1 and 'only natural satellite' in s:
        return {'kind':'unique_satellite'}
    return {'kind':'exact_count'}


def reconcile(p,rows,model,*,as_of,fresh_only=False):
    if p.get('status')!='planned':return dict(status=p.get('status','unsupported'),value=None,records=[],changed=False)
    try:today=date.fromisoformat(as_of)
    except (ValueError,TypeError):return dict(status='uncertain',value=None,records=[],changed=False)
    votes=defaultdict(set);records=[];publisher_values=defaultdict(set)
    candidates=defaultdict(list);similar_groups=defaultdict(set);fingerprints={}
    for r in rows[:40]:
        if not isinstance(r,dict):continue
        url=r.get('url');text=r.get('passage');g=scoped_group(url,p['entity'],p['property']);why=[];value=None
        retrieved=r.get('retrieved_at')
        if not g:why.append('unknown_publisher')
        if r.get('reviewed') is not True:why.append('not_reviewed')
        # Date describes the retrieval observation, NOT publication date.
        try:age=(today-date.fromisoformat(retrieved)).days
        except (TypeError,ValueError):age=-1
        if not 0<=age<=7:why.append('stale_retrieval')
        elif fresh_only and age!=0:why.append('not_fresh_capture')
        index=len(records)
        if not why:
            value=extract(p['entity'],p['property'],text,model)
            if value is None:why.append('no_exact_count')
            else:
                key,exact,numeric=excerpt_key(text,WORDS)
                candidates[value].append((index,g,key,retrieved,url,text))
                publisher_values[g].add(value)
                fingerprints[index]=(exact,numeric)
                similar_groups[numeric].add(exact)
        records.append(dict(url=url,publisher=g,value=value,reasons=why,retrieved_at=retrieved,similar_numeric_excerpt=False))
        if value is not None and not why:
            records[-1]['evidence_form']=evidence_form(p['entity'],p['property'],text,value)
    for i,(exact,numeric) in fingerprints.items():
        records[i]['similar_numeric_excerpt']=len(similar_groups[numeric])>1
    for value,rows_for_value in candidates.items():
        selected=select_evidence(rows_for_value)
        for index,g,*_ in rows_for_value:
            if index in selected:votes[value].add(g)
            else:records[index]['reasons'].append('duplicate_excerpt')
    # All qualified claims count for conflict detection, even a shared
    # excerpt that cannot supply an additional independent publisher vote.
    conflict=len(candidates)>1
    conflicting_publishers=sorted(g for g,values in publisher_values.items() if len(values)>1)
    confirmed=[v for v,gs in votes.items() if len(gs)>=2]
    answer=confirmed[0] if len(confirmed)==1 and not conflict else None
    return dict(status='corroborated' if answer is not None else 'uncertain',value=answer,conflict=conflict,conflicting_publishers=conflicting_publishers,groups={str(v):sorted(gs) for v,gs in votes.items()},records=records,changed=False,
                qualifier='typical adult anatomy' if p['entity'] in ('insect','octopus') else 'public stable count')

def retry_plan(model,question,*,permission=False):
    p=plan(model,question,permission=permission)
    if p.get('status')!='planned':return p
    suffix='anatomy count' if p['property'] in ('leg','bone','tooth','arm') else 'definition count' if p['property']=='side' else 'official count'
    return dict(p,queries=p['queries']+[f"{p['entity']} {p['property']} {suffix}"])
def independent_retry_query(plan,publisher):
    if plan.get('status')!='planned' or len(plan.get('queries',[]))<3:
        return None
    domains=sorted(h for h,g in HOSTS.items() if g==publisher)
    if not domains:return None
    return plan['queries'][2]+' '+ ' '.join('-site:'+h for h in domains)

def research(question,provider,*,permission=False,planner=None,model=None,as_of,capture_review=False,fresh_only=False):
    p=retry_plan(planner or train_planner(),question,permission=permission)
    if p.get('status')!='planned':return dict(plan=p,status=p['status'],value=None,provider_calls=0,changed=False)
    em=model or train();rows=[];calls=[];errors=[]
    def collect(q):
        calls.append(q)
        try:
            got=provider(q)
            if isinstance(got,list):rows.extend(got[:12])
            else:errors.append('invalid_response')
        except Exception:errors.append('provider_error')
    # Stop as soon as credible evidence conflicts or independently agrees.
    for q in p['queries'][:2]:
        collect(q)
        z=reconcile(p,rows,em,as_of=as_of,fresh_only=fresh_only)
        if z.get('conflict') or z['status']=='corroborated':
            break
    # No majority-shopping when credible sources already disagree.
    if z['status']=='uncertain' and not z.get('conflict'):
        # Target the missing independent publisher, not the preferred number.
        groups={g for gs in z.get('groups',{}).values() for g in gs}
        q=p['queries'][2]
        if len(groups)==1:
            known=next(iter(groups))
            q=independent_retry_query(p,known) or q
        collect(q);z=reconcile(p,rows,em,as_of=as_of,fresh_only=fresh_only)
    result=dict(plan=p,provider_calls=len(calls),queries_used=calls,provider_errors=errors,**z)
    # Only a structured attempt summary, no raw URLs, queries, or private
    # conversation data. This is telemetry, never a source vote.
    report=getattr(provider,'report',None)
    if callable(report):
        try:
            summary=report()
            if isinstance(summary,dict):result['provider_report']=summary
        except Exception:pass
    # Internal opt-in only. The API response builder never returns these raw
    # evidence candidates. No user questions or assistant claims are stored.
    if capture_review and z['status']=='corroborated' and not z.get('conflict'):
        eligible=[row for row in rows[:40] if isinstance(row,dict)]
        result['review_rows']=[{k:row[k] for k in ('url','passage','reviewed','retrieved_at')}
          for row,decision in zip(eligible,z['records'])
          if not decision['reasons'] and decision['value']==z['value']]
    return result

