"""Bounded forward reasoning over explicit user-supplied conditional rules.

The model is deliberately not a real-world causal oracle: an implication is
usable only in the direction supplied by the user. Absence is unknown, not
negation; alternative paths do not establish a necessary or unique cause.
"""
from dataclasses import dataclass
import re
from .classifier import norm
from .reasoning_history import previous_questions
from .presentation import presentation_intent

# Finite verb/morphology grammar, not an answer table. No arbitrary stemming:
# decreasing is not logically equivalent to not increasing, for example.
VERBS=(
    ('olur','olmaz'),('gerçekleşir','gerçekleşmez'),('çalışır','çalışmaz'),
    ('akar','akmaz'),('dolar','dolmaz'),('başlar','başlamaz'),('biter','bitmez'),
    ('açılır','açılmaz'),('kapanır','kapanmaz'),('yanar','yanmaz'),
    ('ısınır','ısınmaz'),('soğur','soğumaz'),('ıslanır','ıslanmaz'),
    ('artar','artmaz'),('azalır','azalmaz'),('yükselir','yükselmez'),
    ('düşer','düşmez'),('durur','durmaz'),('değişir','değişmez'),
    ('yağar','yağmaz'),('eser','esmez'),('donar','donmaz'),('erir','erimez'),
    ('birikir','birikmez'),('hareket eder','hareket etmez'),
    ('kayganlaşır','kayganlaşmaz'),('kurur','kurumaz'),
    ('büyür','büyümez'),('küçülür','küçülmez'),('geçer','geçmez'),
    ('üretir','üretmez'),('görülür','görülmez'),('ulaşır','ulaşmaz'),
)
FORMS={norm(word):(norm(pair[0]),i==0) for pair in VERBS for i,word in enumerate(pair)}
DISPLAY={(norm(pair[0]),i==0):word for pair in VERBS for i,word in enumerate(pair)}

# Display forms for nominal state predicates.
STATE_DISPLAY = {
    "nemli": "nemli",
    "sicak": "sıcak",
    "soguk": "soğuk",
    "islak": "ıslak",
    "kuru": "kuru",
    "kapali": "kapalı",
    "acik": "açık",
    "dolu": "dolu",
    "bos": "boş",
    "temiz": "temiz",
    "kirli": "kirli",
    "sert": "sert",
    "yumusak": "yumuşak",
    "agir": "ağır",
    "hafif": "hafif",
}

for state, label in STATE_DISPLAY.items():
    DISPLAY[(state, True)] = label
    DISPLAY[(state, False)] = label + " değil"

# Common surface forms, interpreted only within the user-provided rules.
# They add no real-world facts. No arbitrary stemming or inference from a verb.
VARIANTS={
    'çalışır':('çalışıyor','çalışmış','çalıştığı'),
    'çalışmaz':('çalışmıyor','çalışmamış','çalışmadığı'),
    'dolar':('doluyor','dolmuş','dolduğu'),
    'dolmaz':('dolmuyor','dolmamış','dolmadığı'),
    'akar':('akıyor','akmış','aktığı'),
    'akmaz':('akmıyor','akmamış','akmadığı'),
    'yanar':('yanıyor','yanmış','yandığı'),
    'yanmaz':('yanmıyor','yanmamış','yanmadığı'),
    'açılır':('açılıyor','açılmış','açıldığı'),
    'açılmaz':('açılmıyor','açılmamış','açılmadığı'),
    'kapanır':('kapanıyor','kapanmış','kapandığı'),
    'kapanmaz':('kapanmıyor','kapanmamış','kapanmadığı'),
    'ıslanır':('ıslanıyor','ıslanmış','ıslandığı'),
    'yağar':('yağıyor','yağmış','yağdığı'),
    'ısınır':('ısınıyor','ısınmış','ısındığı'),
    'başlar':('başlıyor','başlamış','başladığı'),
    'durur':('duruyor','durmuş','durduğu'),
    'olur':('oluyor','olmuş','olduğu'),
    'görülür':('görülüyor','görülmüş','görüldüğü'),
    'yükselir':('yükseliyor','yükselmiş','yükseldiği'),
    'artar':('artıyor','artmış','arttığı'),
}
NOMINAL={FORMS[norm(base)]:norm(variants[2]) for base,variants in VARIANTS.items()}
for base,variants in VARIANTS.items():
    for form in variants[:2]:
        FORMS[norm(form)]=FORMS[norm(base)]
VERB_PATTERN='(?:'+'|'.join(re.escape(x) for x in sorted(FORMS,key=len,reverse=True))+')'
SUBJECT=r'[a-z]{1,24}(?: [a-z]{1,24}){0,5}'
FOLLOW_PREFIX=r'^(?:peki ya|peki|ya|o zaman|bu durumda|yani),? '
FORBIDDEN=set('ve veya eger peki neden niye ne nasil kim hangi mi mu ise zaman durumda yani ya yalnizca sadece borc borcum borcu odeme odemem para sifre sifrem adres adresim alarm kaydet kaydetme sil arastir dogrula web telefonum hesabim'.split())

@dataclass(frozen=True,order=True)
class Event:
    subject:str
    verb:str
    positive:bool
    def opposite(self):
        return Event(self.subject,self.verb,not self.positive)

@dataclass(frozen=True)
class Rule:
    inputs:tuple
    output:Event

@dataclass(frozen=True)
class Query:
    assumptions:tuple|None
    target:Event|None
    explain_only:bool=False
    style:str|None=None
    isolated:bool=False


def _clean(text):
    if not isinstance(text,str) or not 0<len(text)<=240 or re.search(r'[\n\r:"/@\\]',text):return ''
    return re.sub(r'\s+',' ',norm(text).strip())


def _event(text,conditional=False):
    text=text.strip()
    if conditional:
        # The conditional suffix is on the finite verb, not any noun.
        if text.endswith(' ise'):text=text[:-4]
        elif text.endswith(('ysa','yse')):text=text[:-3]
        elif text.endswith(('sa','se')):text=text[:-2]
        else:return None
    m=re.fullmatch(rf'({SUBJECT}) ({VERB_PATTERN})',text)
    if not m:
        return _state_event(text)
    if set(m[1].split()) & FORBIDDEN:
        return None
    verb,positive=FORMS[m[2]]
    return Event(m[1],verb,positive)



def _state_event(text):
    states = (
        "nemli", "sicak", "soguk", "islak",
        "kuru", "kapali", "acik", "dolu",
        "bos", "temiz", "kirli", "sert",
        "yumusak", "agir", "hafif"
    )
    pattern = "|".join(states)
    m = re.fullmatch(
        rf"({SUBJECT}) ({pattern})(?:(?:dir|dur|tir|tur)| (degil(?:dir)?))?",
        text
    )
    if not m:
        return None
    if set(m[1].split()) & FORBIDDEN:
        return None
    return Event(m[1], m[2], not bool(m[3]))


def _conditionals(text):
    # Each conjunction member must be an explicit conditional. Never flatten
    # "or" or assume that one conjunct alone is sufficient.
    conds=text.split(' ve ')
    if not 1<=len(conds)<=3:return None
    items=tuple(_event(c,conditional=True) for c in conds)
    return tuple(dict.fromkeys(items)) if all(items) else None


def _split_condition(text):
    text=re.sub(r'^eger ','',text,count=1)
    # Try every possible word boundary, but accept only a unique valid parse.
    # The consequent is parsed separately by the caller.
    candidates=[]
    for i,c in enumerate(text):
        if c not in (' ', ','):continue
        prefix=text[:i].strip().rstrip(',')
        tail=text[i:].lstrip(' ,')
        if not prefix or not tail or not prefix.endswith(('sa','se',' ise')):continue
        conds=_conditionals(prefix)
        if conds:candidates.append((conds,tail))
    return list(dict.fromkeys(candidates))


def parse_rule(text):
    choices=[]
    for conds,tail in _split_condition(text):
        event=_event(tail)
        if event:choices.append(Rule(conds,event))
    choices=list(dict.fromkeys(choices))
    return choices[0] if len(choices)==1 else None


def _genitives(subject):
    # Normalized exact candidates for an already supplied subject only.
    stem=subject
    if stem.endswith(('k','p','t')):
        softened=stem[:-1]+{'k':'g','p':'b','t':'d'}[stem[-1]]
    else:softened=stem
    vowel=stem[-1] in 'aeiou'
    tails=('nin','nun') if vowel else ('in','un')
    return {base+suffix for base in (stem,softened) for suffix in tails}|({'suyun'} if stem=='su' else set())


def _certainty_target(text,events):
    m=re.fullmatch(r'(.+) kesin (?:mi|midir)',text)
    if not m:return None
    direct=_event(m[1])
    if direct:return direct
    options={e for e in events if (e.verb,e.positive) in NOMINAL
             and any(m[1]==subject+' '+NOMINAL[e.verb,e.positive] for subject in _genitives(e.subject))}
    return next(iter(options)) if len(options)==1 else None


def parse_query(text,allow_follow=False,events=(),allow_open=False):
    text=_clean(text)
    if not text:return None
    if allow_follow:
        style=presentation_intent(text)
        if style:return Query(None,None,True,style)
        text=re.sub(FOLLOW_PREFIX,'',text,count=1)
    # Explicit interrogative particle or "ne olur" is enough without a
    # question mark. Ordinary assertions are never accepted as questions.
    text=text.rstrip(' ?.!')
    def target(t):
        if t=='ne olur':return None,True,False
        certain=_certainty_target(t,events)
        if certain:return certain,True,True
        m=re.fullmatch(r'(.+) (?:mi|mu|midir|mudur)',t)
        event=_event(m[1]) if m else None
        return event,event is not None,False
    choices=[]
    for conds,tail in _split_condition(re.sub(r'^(?:yalnizca|sadece) ','',text,count=1)):
        event,ok,certain=target(tail)
        if ok:choices.append(Query(conds,event,isolated=certain))
    choices=list(dict.fromkeys(choices))
    if len(choices)==1:return choices[0]
    if choices:return None
    event,ok,certain=target(text)
    return Query(None,event) if ok and (event is not None or allow_open) else None


def parse_scenario(message):
    text=_clean(message)
    # Multiple complete statements, one question; strictly bounded.
    parts=re.split(r'[.;]\s+',text)
    if not 2<=len(parts)<=10:return None
    facts=[];rules=[]
    for part in parts[:-1]:
        r=parse_rule(part)
        if r:rules.append(r)
        else:
            event=_event(part)
            if not event:return None
            facts.append(event)
    events=_events(tuple(facts),tuple(rules))
    query=parse_query(parts[-1],events=events,allow_open=True)
    if not query or query.explain_only or not rules or (query.assumptions is None and not facts):return None
    return tuple(facts),tuple(rules),query


def _events(facts,rules):
    events=set(facts)
    for rule in rules:events.update((*rule.inputs,rule.output))
    return events|{event.opposite() for event in events}


def derive(rules,assumptions):
    """Monotone forward closure plus a finite proof DAG.

    Values are the proof producing a literal: None marks a supplied premise,
    a Rule marks a derivation. Conflicts are retained; only explicit rules can introduce
    new consequences (no logical explosion). No backward/contrapositive traversal.
    """
    if len(rules)>9 or len(assumptions)>16:raise ValueError('too many premises')
    known={a:None for a in assumptions}
    # At most one new output per rule. A cycle with no seed yields nothing.
    for _ in range(len(rules)+1):
        changed=False
        for rule in rules:
            if rule.output not in known and all(p in known for p in rule.inputs):
                known[rule.output]=rule
                changed=True
        if not changed:break
    conflicts=sorted({a for a in known if a.positive and a.opposite() in known})
    return known,conflicts


def _labels(original):
    # Render only supplied event labels. Restore Turkish spelling from the
    # user text, never use an assistant response as evidence.
    labels={}
    for word in re.findall(r'[^\W\d_]+',original,re.UNICODE):
        labels.setdefault(norm(word),word.lower())
    def event_label(a):
        subject=' '.join(labels.get(w,w) for w in a.subject.split())
        return subject+' '+DISPLAY[(a.verb,a.positive)]
    return event_label


def _proof_rules(known,goals):
    """Collect the proof DAG in dependency order, not merely its last edge."""
    used=set();ordered=[]
    def visit(event):
        rule=known.get(event)
        if rule is None or rule in used:return
        for p in rule.inputs:visit(p)
        used.add(rule);ordered.append(rule)
    for goal in goals:visit(goal)
    return ordered


def _quote(label,event):
    return '“'+label(event)+'”'


def _join(labels):
    items=list(labels)
    return ', '.join(items[:-1])+' ve '+items[-1] if len(items)>1 else (items[0] if items else '')


def _conditional(label,event):
    text=label(event)
    vowels=[c for c in text if c in 'aeıioöuü']
    return text+('se' if vowels and vowels[-1] in 'eiöü' else 'sa')


def _cap(text):
    return ('İ'+text[1:] if text.startswith('i') else text[0].upper()+text[1:]) if text else text


def _proof_prose(proofs,label):
    """Verbalize supplied rule edges, joining simple forward chains."""
    paragraphs=[];i=0
    while i<len(proofs):
        r=proofs[i]
        initial=_join(_conditional(label,p) for p in r.inputs)
        results=[r.output];i+=1
        while i<len(proofs) and proofs[i].inputs==(results[-1],):
            results.append(proofs[i].output);i+=1
        if len(results)>1:
            text=_cap(initial)+', önce '+label(results[0])+', ardından '+_join(label(e) for e in results[1:])+'.'
        else:
            text=_cap(initial)+', '+label(results[0])+'.'
        paragraphs.append(text)
    return ' '.join(paragraphs)


def _unknown_explanation(target,rules,assumptions,known,label,why):
    """Diagnose directional errors and specific unsatisfied rules.

    Hypothetical assumptions are tested against the same rules; they are
    never added to actual facts or claimed as real-world evidence.
    """
    quote=lambda e:_quote(label,e)
    producers=[r for r in rules if r.output==target]
    # Can the asked conclusion instead produce one of the given assumptions?
    # A proof in that direction is illustrative, never a reverse inference.
    hypothetical,_=derive(rules,(target,))
    reverse=[a for a in assumptions if hypothetical.get(a) is not None]
    if reverse and not producers:
        paths=_proof_rules(hypothetical,reverse)
        flow='; '.join(' + '.join(label(p) for p in r.inputs)+' → '+label(r.output) for r in paths)
        if why:
            # The previous answer already described the forward chain.
            # A why followup explains what the observed result cannot prove,
            # using the actual premises and target, without repeating the proof.
            observed=_join(quote(a) for a in reverse)
            noun='bilgisi' if len(reverse)==1 else 'bilgileri'
            answer=f'Bağlantının yönü önemli. {observed} {noun}, {quote(target)} sonucunu tek başına kanıtlamaz; verilen kuralın tersi geçerli olmak zorunda değil.'
        else:
            answer='Hayır, bunu kesin olarak çıkaramayız. Kurallar '+flow+' yönünde verilmiş; ters yönde bir kural yok.'
    elif producers:
        descriptions=[]
        missing_rules=[]
        for r in producers:
            missing=[p for p in r.inputs if p not in known]
            present=[p for p in r.inputs if p in known]
            blocked=[p for p in missing if p.opposite() in known]
            unknown=[p for p in missing if p.opposite() not in known]
            line=''
            if len(producers)>1:
                line='Bir yol: '+_join(quote(p) for p in r.inputs)+'. '
            if present:
                line+=_join(quote(p) for p in present)+(' koşulu sağlanıyor. ' if len(present)==1 else ' koşulları sağlanıyor. ')
            if blocked:
                line+=_join(quote(p.opposite()) for p in blocked)+' bilgisi, bu kuraldaki '+_join(quote(p) for p in blocked)+' koşuluyla uyuşmuyor. '
            if unknown:
                line+=('Ancak ' if present else '')+_join(quote(p) for p in unknown)+(' koşulu belirtilmemiş.' if len(unknown)==1 else ' koşulları belirtilmemiş.')
            descriptions.append(line.strip())
            missing_rules.append((r,missing,blocked))
        answer=('Birlikte sağlanması gereken koşullara bakalım. ' if why else
                'Bu bilgi '+('tek başına yeterli değil. ' if assumptions else 'yeterli değil. '))+' '.join(descriptions[:3])
        if len(descriptions)>3:answer+=' Diğer verilen yollarda da eksik koşullar var.'
        # On explanation follow-up, describe an upstream gap, if any.
        if why:
            for _,missing,_ in missing_rules:
                linked=False
                for need in missing:
                    for upstream in rules:
                        if upstream.output!=need:continue
                        gap=[p for p in upstream.inputs if p not in known and p!=target]
                        if gap:
                            answer+=' Ayrıca '+quote(need)+' sonucuna ulaşmak için verilen diğer kuralda '+_join(quote(p) for p in gap)+' eksik.'
                            linked=True;break
                    if linked:break
                if linked:break
        # A concrete additional condition is a sufficient hypothetical route,
        # not a claim that it is the only possible condition in reality.
        for _,missing,blocked in missing_rules:
            if why or blocked:continue
            trial,conflicts=derive(rules,tuple(dict.fromkeys(assumptions+tuple(missing))))
            if target in trial and not conflicts:
                answer+=' Mevcut varsayımlara '+_join(quote(p) for p in missing)+' bilgisini de eklersek, bu kurala göre '+label(target)+'.'
                break
    else:
        answer=('Verdiğin kurallarda '+quote(target)+' sonucunu üreten bir bağlantı yok. '
                'Bu yüzden bunu doğrulayacak bilgi eksik.')
    if why:
        # Construct two consistent possibilities when allowed by the rules.
        # Not every unknown permits both; avoid claiming otherwise.
        _,yes_conf=derive(rules,assumptions+(target,))
        _,no_conf=derive(rules,assumptions+(target.opposite(),))
        if not yes_conf and not no_conf:
            answer+=' Verilen bilgilerle '+quote(target)+' ve '+quote(target.opposite())+' olasılıklarının ikisi de çelişkisiz kalıyor.'
        else:
            answer+=' Bu nedenle yalnızca verilen kuralların ileri yönündeki çıkarımlarını kullanabiliriz.'
    return answer


def _compact_unknown(target,rules,known,label,simple=False):
    quote=lambda e:_quote(label,e)
    options=[]
    for rule in rules:
        if rule.output!=target:continue
        missing=[p for p in rule.inputs if p not in known]
        if not missing:continue
        blocked=[p for p in missing if p.opposite() in known]
        description=_join(quote(p) for p in missing)+(' koşulu' if len(missing)==1 else ' koşulları')
        if blocked:
            description+=' için ters bilgi var: '+_join(quote(p.opposite()) for p in blocked)
        else:description+=' eksik'
        options.append(description)
    if not options:return quote(target)+' sonucunu veren bir kural yok; bu yüzden kesin olarak bilemeyiz.'
    extra='; diğer verilen yollar da eksik' if len(options)>2 else ''
    return ('Şimdilik ' if simple else '')+quote(target)+' diyemeyiz: '+'; '.join(options[:2])+extra+'.'


def render(facts,rules,query,original):
    assumptions=tuple(dict.fromkeys((() if query.isolated else facts)+(query.assumptions or ())))
    known,conflicts=derive(rules,assumptions)
    label=_labels(original)
    quote=lambda e:_quote(label,e)
    scope=' Bu, verdiğin kuralların sonucu; gerçek dünyada tek veya kesin neden olduğunu kanıtlamaz.'
    if conflicts:
        a=conflicts[0];proofs=_proof_rules(known,(a,a.opposite()))
        answer=f'Burada bir çelişki var: hem {quote(a)} hem {quote(a.opposite())} çıkıyor.'
        if proofs:answer+=' '+_proof_prose(proofs,label)
        answer+=' Bu iki bilgi bağdaşmadığından önce çelişkiyi gidermek gerekir.'
        status='conflict'
    elif query.target is None:
        derived=[event for event,proof in known.items() if proof is not None]
        if not derived:
            answer='Verdiğin '+_join(quote(a) for a in assumptions)+' koşullarından yeni bir sonuç çıkmıyor.'
            if rules:
                r=rules[0];missing=[p for p in r.inputs if p not in known]
                if missing:answer+=' Örneğin '+quote(r.output)+' için '+_join(quote(p) for p in missing)+' bilgisi eksik.'
            status='insufficient'
        else:
            # The proof prose already states every derived event; do not
            # enumerate the very same results again before the explanation.
            intro='Gerekçesi şu: ' if query.explain_only else 'Verdiğin kurallara göre: '
            answer=intro+_proof_prose(_proof_rules(known,derived),label)+scope
            status='derived'
    elif query.target in known or query.target.opposite() in known:
        yes=query.target in known
        event=query.target if yes else query.target.opposite()
        proofs=_proof_rules(known,(event,))
        if not proofs:
            answer=('Bu bir çıkarım değil: ' if query.explain_only else ('Evet' if yes else 'Hayır')+'. ')+quote(event)+' zaten verilen varsayımlardan biri; bunu yeniden çıkarmamız gerekmiyor.'
        elif query.explain_only:
            answer='Gerekçesi şu: '+_proof_prose(proofs,label)+scope
        else:
            answer=('Evet' if yes else 'Hayır')+', bu kurallara göre '+quote(event)+'. '+_proof_prose(proofs,label)+scope
        status='supported' if yes else 'refuted'
    else:
        answer=(_compact_unknown(query.target,rules,known,label,query.style=='simple') if query.style in ('brief','simple')
                else _unknown_explanation(query.target,rules,assumptions,known,label,query.explain_only))
        status='insufficient'
    if query.style in ('brief','simple') and status in ('supported','refuted'):
        prefix='Evet' if status=='supported' else 'Hayır'
        if query.style=='brief':answer=prefix+', verilen bilgilere göre '+label(event)+'.'
        elif proofs:answer=prefix+'. '+_proof_prose(proofs,label)+' Bu sonuç, verdiğin kurallara dayanıyor.'
        else:answer=prefix+'. '+quote(event)+' bilgisi zaten verilmiş.'
    elif query.style in ('brief','simple') and status=='conflict':
        answer='İki bilgi çelişiyor: '+quote(a)+' ve '+quote(a.opposite())+'. Bu nedenle kesin cevap veremeyiz.'
    elif query.style=='brief' and status=='derived':
        answer='Kurallara göre '+_join(quote(e) for e in derived)+'.'
    if query.isolated and facts:
        # State the scope on the new hypothetical, not on every followup.
        # Explicit short/simple styles keep a minimal reminder of that scope.
        if not query.explain_only:
            answer+=' Bu kez yalnızca yeni varsayımı esas alıyoruz.'
        elif query.style in ('brief','simple'):
            answer='Bu varsayım altında: '+answer
    return dict(answer=answer,writes=False,web_search=False,reasoning_version='lesson39',
                conversation_presentation_version='lesson45',
                evidence_status='conditional_premise_inference',reasoning_status=status,
                **({'presentation_version':'lesson40','presentation_style':query.style} if query.style else {}))


def _advance(base,current):
    if current.explain_only:
        return Query(base.assumptions,base.target,True,current.style,base.isolated)
    return Query(current.assumptions if current.assumptions is not None else base.assumptions,
                 current.target,isolated=current.isolated if current.assumptions is not None else base.isolated)


def _follow(text,events):
    query=parse_query(text,allow_follow=True,events=events,allow_open=True)
    if query and (query.explain_only or re.match(FOLLOW_PREFIX,_clean(text))):
        return query
    return None


def _batch(message):
    # A whole pasted chain must consist ONLY of valid questions. No partial
    # execution, no splitting or dispatching arbitrary topics/actions.
    if not isinstance(message,str) or not 0<len(message)<=240:return None
    chunks=re.findall(r'[^?]+\?',message)
    if not 2<=len(chunks)<=4 or ''.join(chunks).strip()!=message.strip():return None
    chunks=[chunk.strip() for chunk in chunks]
    scenario=parse_scenario(chunks[0])
    if not scenario:return None
    facts,rules,query=scenario
    events=_events(facts,rules)
    answers=[render(facts,rules,query,chunks[0])]
    for text in chunks[1:]:
        current=_follow(text,events)
        if current is None:return None
        query=_advance(query,current)
        answers.append(render(facts,rules,query,message))
    return facts,rules,query,answers


def answer_conditional(message,history=None):
    scenario=parse_scenario(message)
    if scenario:return render(*scenario,message)
    batch=_batch(message)
    if batch:
        _,_,_,answers=batch
        return dict(answers[-1],answer='\n\n'.join(f'{i}. {a["answer"]}' for i,a in enumerate(answers,1)),
                    reasoning_version='lesson43',reasoning_batch_count=len(answers),
                    reasoning_batch_statuses=[a['reasoning_status'] for a in answers])
    if not _clean(message) or not (presentation_intent(message) or re.match(FOLLOW_PREFIX,_clean(message))):return None
    pending=[message]
    for earlier in previous_questions(message,history,limit=8):
        scenario=parse_scenario(earlier)
        if not scenario:
            batch=_batch(earlier)
            if batch:scenario=batch[:3]
        if scenario:
            facts,rules,query=scenario
            events=_events(facts,rules)
            for text in reversed(pending):
                current=_follow(text,events)
                if not current:return None
                query=_advance(query,current)
            return render(facts,rules,query,' '.join([earlier]+list(reversed(pending))))
        # Stop at unrecognized turns. Certainty questions may need the
        # scenario's vocabulary, so validate them in chronological replay.
        if not _clean(earlier) or not (presentation_intent(earlier) or re.match(FOLLOW_PREFIX,_clean(earlier))):return None
        pending.append(earlier)
    return None


# LESSON32_EVENT_GRAMMAR

_LESSON32_VERBS = [
    ("kesilir","kesilmez","kesilir","kesilmez"),
    ("gider","gitmez","gider","gitmez"),
    ("yumus ar".replace(" ",""),"yumusamaz","yumuşar","yumuşamaz"),
    ("calar","calmaz","çalar","çalmaz"),
    ("gelir","gelmez","gelir","gelmez"),
    ("var","yok","var","yok"),
    ("bozulur","bozulmaz","bozulur","bozulmaz"),
    ("kir ilir".replace(" ",""),"kirilmaz","kırılır","kırılmaz"),
    ("patlar","patlamaz","patlar","patlamaz"),
    ("genisler","genislemez","genişler","genişlemez"),
    ("daralir","daralmaz","daralır","daralmaz"),
    ("hizlanir","hizlanmaz","hızlanır","hızlanmaz"),
    ("yavaslar","yavaslamaz","yavaşlar","yavaşlamaz"),
    ("tukenir","tukenmez","tükenir","tükenmez"),
    ("birlesir","birlesmez","birleşir","birleşmez"),
    ("ayrilir","ayrilmaz","ayrılır","ayrılmaz"),
    ("cozulur","cozulmez","çözülür","çözülmez"),
    ("sertlesir","sertlesmez","sertleşir","sertleşmez"),
    ("siser","sismez","şişer","şişmez"),
    ("buzlasir","buzlasmaz","buzlaşır","buzlaşmaz")
]

for pos,neg,trpos,trneg in _LESSON32_VERBS:
    FORMS[pos]=(pos,True)
    FORMS[neg]=(pos,False)
    DISPLAY[(pos,True)]=trpos
    DISPLAY[(pos,False)]=trneg

FORMS["vardir"]=("var",True)
FORMS["yoktur"]=("var",False)

VERB_PATTERN="(?:"+"|".join(
    re.escape(x) for x in
    sorted(FORMS,key=len,reverse=True)
)+")"

_event_previous32=_event

def _event(text,conditional=False):
    text=text.strip()

    if conditional:
        aliases={
            "kesildiginde":"kesilirse",
            "durdugunda":"durursa",
            "acildiginda":"acilirsa",
            "calistiginda":"calisirsa",
            "yagdiginda":"yagarsa",
            "islandiginda":"islanirsa"
        }

        for old,new in aliases.items():
            if text.endswith(" "+old):
                text=text[:-len(old)]+new
                break

    if text.startswith("alarm "):
        m=re.fullmatch(
            r"alarm (calar|calmaz)"
            + (r"(?:sa|se)" if conditional else ""),
            text
        )
        if m:
            return Event(
                "alarm","calar",m[1]=="calar"
            )

    return _event_previous32(text,conditional)

_conditionals_previous32=_conditionals

def _conditionals(text):
    result=_conditionals_previous32(text)

    if result:
        return result

    m=re.fullmatch(
        r"([a-z]+(?: ve [a-z]+){1,2}) (varsa|yoksa)",
        text
    )

    if m and m[2]=="varsa":
        items=tuple(
            _event(x+" varsa",conditional=True)
            for x in m[1].split(" ve ")
        )

        if all(items):
            return tuple(dict.fromkeys(items))

    return None

_split_condition_previous32=_split_condition

def _split_condition(text):
    aliases={
        "kesildiginde":"kesilirse",
        "durdugunda":"durursa",
        "acildiginda":"acilirsa",
        "calistiginda":"calisirsa",
        "yagdiginda":"yagarsa",
        "islandiginda":"islanirsa"
    }

    for old,new in aliases.items():
        text=re.sub(r"\b"+old+r"\b",new,text)

    return _split_condition_previous32(text)


# LESSON33_IMPLICIT_SUBJECT

FORMS["genlesir"]=("genlesir",True)
FORMS["genlesmez"]=("genlesir",False)

DISPLAY[("genlesir",True)]="genleşir"
DISPLAY[("genlesir",False)]="genleşmez"

VERB_PATTERN="(?:"+"|".join(
    re.escape(x) for x in
    sorted(FORMS,key=len,reverse=True)
)+")"

_parse_rule_previous33=parse_rule

def parse_rule(text):
    previous=_parse_rule_previous33(text)

    if previous is not None:
        return previous

    choices=[]

    for conds,tail in _split_condition(text):
        if len(conds)!=1:
            continue

        if tail not in FORMS:
            continue

        subject=conds[0].subject

        event=_event(subject+" "+tail)

        if event is not None:
            choices.append(Rule(conds,event))

    choices=list(dict.fromkeys(choices))

    return choices[0] if len(choices)==1 else None
