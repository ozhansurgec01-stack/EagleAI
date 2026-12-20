"""Parse bounded Turkish comparison premises, then infer graph order."""
import re
from .classifier import norm
from .order import infer_order
from .reasoning_history import previous_questions
from .presentation import presentation_intent

ENTITY=r"[a-z]{1,32}"
RELATIONS={'buyuk':('size',False),'kucuk':('size',True),
           'uzun':('height',False),'kisa':('height',True),
           'agir':('weight',False),'hafif':('weight',True),
           'yasli':('age',False),'genc':('age',True),
           'hizli':('speed',False),'yavas':('speed',True)}
ADJ='(?:'+'|'.join(RELATIONS)+')'
COMPARISON=rf"({ENTITY}),? ({ENTITY}?)'? ?(?:dan|den|tan|ten) (?:daha )?({ADJ})"
# The entity is non-greedy so attached ablative suffixes are stripped.

def split_order(message):
    if not isinstance(message,str) or len(message)>240:
        return None
    s=norm(message).replace('’',"'").strip()
    s=re.sub(r'\s+',' ',s)
    # A comma following a complete relationship separates premises; a
    # comma after the subject does not. Keep all other prose rejected.
    s=re.sub(rf'\b({ADJ}),\s+',r'\1. ',s)
    return re.split(r'[.;]\s+',s)

def answer_order(message,*,display_text=None,style=None):
    parts=split_order(message)
    if not parts or not 2<=len(parts)<=9:
        return None
    facts=[];dimensions=set()
    for part in parts[:-1]:
        m=re.fullmatch(COMPARISON,part)
        if not m:return None
        left,right,adj=m.groups()
        dimension,reverse=RELATIONS[adj]
        dimensions.add(dimension)
        facts.append((right,left) if reverse else (left,right))
    if len(dimensions)!=1:return None
    dimension=next(iter(dimensions))
    q=re.sub(r'\?\s*(?:neden|nasil)\??$','?',parts[-1]).rstrip(' ?.!')
    # Display literal names from the premises, not a manufactured name.
    names={}
    for word in re.findall(r"[^\W\d_]+",display_text or message,re.UNICODE):
        names.setdefault(norm(word),word)
    def display(x):
        return x.upper() if len(x)==1 else names.get(x,x.capitalize())
    nodes=sorted({x for edge in facts for x in edge})
    unknown='Verilen bilgilerle kesin bir sonuç çıkarılamaz.'
    conflict='Verilen öncüller birbiriyle çelişiyor.'
    # Proof edges are expressed in the direction actually established by the
    # graph. Do not invent unsupported comparisons when paths are partial.
    labels={'size':'büyük','height':'uzun','weight':'ağır','age':'yaşlı','speed':'hızlı'}
    extremes={'buyuk':'büyük','kucuk':'küçük','uzun':'uzun','kisa':'kısa','agir':'ağır','hafif':'hafif','yasli':'yaşlı','genc':'genç','hizli':'hızlı','yavas':'yavaş'}
    adj_label=labels[dimension]
    def describe(paths):
        edges=list(dict.fromkeys((a,b) for path in paths for a,b in zip(path,path[1:])))
        # Turkish apostrophe + harmony is better avoided for arbitrary names.
        return '; '.join(f'{display(a)}, {display(b)} ile karşılaştırıldığında daha {adj_label}' for a,b in edges)+'.'

    m=re.fullmatch(rf"en ({ADJ}) (?:kim(?:dir)?|hangisi(?:dir)?)",q)
    if m:
        d,reverse=RELATIONS[m[1]]
        if d!=dimension:return None
        outcomes={(a,b):infer_order(facts,a,b) for a in nodes for b in nodes if a!=b}
        if infer_order(facts,nodes[0],nodes[0])['status']=='conflict':
            answer=conflict
        else:
            winners=[a for a in nodes if all(outcomes[a,b]['status']==('less' if reverse else 'greater') for b in nodes if b!=a)]
            if len(winners)!=1 or len(nodes)<2:
                answer=unknown
                if style:
                    candidates=[a for a in nodes if not any(outcomes[a,b]['status']==('greater' if reverse else 'less') for b in nodes if b!=a)]
                    pairs=[(a,b) for i,a in enumerate(candidates) for b in candidates[i+1:] if outcomes[a,b]['status']=='unknown']
                    if pairs:
                        a,b=pairs[0];answer=f'{display(a)} ile {display(b)} arasındaki {adj_label} olma sırası bilinmiyor; en {extremes[m[1]]} olanı kesin seçemeyiz.'
            else:
                winner=winners[0]
                paths=[outcomes[winner,b]['proof'] for b in nodes if b!=winner]
                proof=' > '.join(display(x) for x in max(paths,key=len))
                answer=f'{display(winner)}. Verilen ilişkilerde {display(winner)} diğerlerinin hepsiyle karşılaştırılabiliyor. Örneğin: {proof}.'
                if style is None:answer=f'{display(winner)}. '+describe(paths)
                if style=='brief':answer=f'{display(winner)}.'
                elif style=='explain':
                    answer=describe(paths)+f' Bu ilişkilerin tamamı değerlendirildiğinde cevap {display(winner)}.'
                elif style=='simple':
                    answer=f'{display(winner)} en {extremes[m[1]]} olan kişi; çünkü verilen ilişkilerden {display(winner)} ile diğer herkesin sırasını belirleyebiliyoruz. ' + describe(paths)
    else:
        m=re.fullmatch(COMPARISON+r' (?:mi|mu|mı|mü)',q)
        if not m:return None
        left,right,adj=m.groups()
        d,reverse=RELATIONS[adj]
        if d!=dimension:return None
        r=infer_order(facts,right,left) if reverse else infer_order(facts,left,right)
        if r['status']=='conflict':answer=conflict
        elif r['status']=='unknown':
            answer=unknown if not style else f'{display(left)} ile {display(right)} arasında bu karşılaştırmayı yapmaya yetecek bir bağlantı verilmemiş.'
        else:
            proof=' > '.join(display(x) for x in r['proof'])
            prefix='Evet. ' if r['status']=='greater' else 'Hayır. '
            answer=prefix+'Verilen bilgilere göre: '+proof+'.'
            if style=='brief':answer=prefix.strip()
            elif style in ('explain','simple'):answer=prefix+describe([r['proof']])
    return {'answer':answer,'web_search':False,'writes':False,**({'presentation_version':'lesson40','presentation_style':style} if style else {})}

def order_followup_question(message):
    if not isinstance(message,str) or len(message)>240 or '\n' in message or '\r' in message:return None
    q=norm(message).replace('’',"'").strip().rstrip(' ?.!')
    m=re.fullmatch(r'(?:peki ya|peki|ya|o zaman|bu durumda|yani),? (.+)',q)
    if not m:return None
    q=m[1]
    if re.fullmatch(rf"en ({ADJ}) (?:kim(?:dir)?|hangisi(?:dir)?)",q) or re.fullmatch(COMPARISON+r' (?:mi|mu)',q):
        return q
    return None

def answer_order_followup(message,history):
    style=presentation_intent(message)
    q=order_followup_question(message)
    if not q and not style:return None
    pending=[]
    for previous in previous_questions(message,history,limit=8):
        if presentation_intent(previous):continue
        earlier=order_followup_question(previous)
        if earlier:
            pending.append(earlier);continue
        if not answer_order(previous):return None
        parts=split_order(previous)
        if any(answer_order('. '.join(parts[:-1]+[old+'?'])) is None for old in pending):return None
        target=q or (pending[0] if pending else parts[-1])
        result=answer_order('. '.join(parts[:-1]+[target.rstrip('?')+'?']),display_text=previous+' '+message,style=style)
        if result:result.update(reasoning_version='lesson31',evidence_status='premise_inference')
        return result
    return None
