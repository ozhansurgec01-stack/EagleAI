"""Learns research intent; narrowly scoped public count query construction.
No unrestricted forwarding of user utterances. Registry lists public entities
and count properties, not answers. An explicit public-search consent is needed.
"""
import re,json
from pathlib import Path
from sklearn.feature_extraction import DictVectorizer
from sklearn.linear_model import LogisticRegression
from memory_intent import features
from train_propositions import norm
from research_intent_curriculum import TRAIN,FRESH

# Stable catalog of bilingual public entities. No answer values.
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
'adult human':(('yetiskin insan','yetiskin insanda','yetiskin insanin','bir yetiskinin'), 'adult human',('bone','tooth')),
}
PROPS={'moon':('uydu','uydusu','uyduya','uydudan'),'planet':('gezegen','gezegeni','gezegene','gezegenden'),'leg':('bacak','bacagi','bacaga','bacaktan'),'side':('kenar','kenari','kenara','kenardan'),'bone':('kemik','kemigi','kemige','kemikten'),'tooth':('dis','disi','dise','disten')}
TAIL=r'(?:var|vardir|sahip|sahiptir|olur|olusur|bulunur|bulunmaktadir)'
def train():
    v=DictVectorizer();m=LogisticRegression(C=2,solver='lbfgs',max_iter=1000,random_state=42,class_weight='balanced').fit(v.fit_transform([features(s) for s,k in TRAIN]),[k for s,k in TRAIN]);return v,m
def classify(model,text):
    v,m=model;p=m.predict_proba(v.transform([features(text)]))[0];i=int(p.argmax());return str(m.classes_[i]),float(p[i])
def slots(text):
    # Retain all words; punctuation only accepted at known positions; no
    # arbitrary suffix trimming, extra private words, URLs or instructions.
    t=norm(text).strip()
    t=re.sub(r"(?<=\w)['’](?=\w)",'',t)
    found=[]
    for key,(aliases,en,props) in TOPICS.items():
        for a in aliases:
            for prop in props:
                for b in PROPS[prop]:
                    if re.fullmatch(re.escape(a)+r' kac '+re.escape(b)+r' '+TAIL+r'\??',t):found.append((key,prop,en))
    return next(iter(set(found))) if len(set(found))==1 else None

def plan(model,text,*,permission=False):
    if not isinstance(text,str) or len(text)>240:return dict(status='clarification',queries=[])
    label,confidence=classify(model,text);s=slots(text)
    out=dict(intent=label,confidence=confidence,queries=[])
    if not s:return dict(out,status='local_only' if label in ('private','action') else 'unsupported')
    if not permission:return dict(out,status='permission_required')
    # Explicit syntactic public grammar is the authority, ML is advisory.
    entity,prop,en=s
    plural={'tooth':'teeth'}.get(prop,prop+'s')
    return dict(out,status='planned',entity=entity,property=prop,queries=[f'How many {plural} does {en} have?',f'{en} number of {plural}'])
if __name__=='__main__':
    assert not {norm(s) for s,k in TRAIN}&{norm(s) for s,k in FRESH}
    m=train();cases=[dict(text=s,expected=k,predicted=classify(m,s)[0],plan=plan(m,s,permission=True)) for s,k in FRESH]
    out=dict(training=len(TRAIN),correct=sum(x['expected']==x['predicted'] for x in cases),total=len(cases),nonpublic_sent=sum(bool(x['plan']['queries']) and x['expected']!='public' for x in cases),cases=cases)
    print({k:v for k,v in out.items() if k!='cases'})
    for x in cases:
        if x['expected']!=x['predicted']:print('FAIL',x['text'],x['expected'],x['predicted'])
    Path(__file__).with_name('research_planner_results.json').write_text(json.dumps(out,ensure_ascii=False,indent=2))
