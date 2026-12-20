"""Follow-up: more conversational rule/fact/query examples, symmetric negation,
strict abstention on unsupported scope, dialogue segmentation and latest query.
Original lesson-15 evaluation retained unchanged; first test now regression.
"""
import re,json
from pathlib import Path
from sklearn.feature_extraction import DictVectorizer
from sklearn.linear_model import LogisticRegression
from train_rule_language import tokenize,utterance_features,token_features,parse,spans,UNCERTAIN,literal as old_literal
from rule_language_curriculum import TRAIN
from rule_language_v2_curriculum import EXTRA
from logic_inference import query
from rule_dialogue_test import CASES as OLD_CASES,c,run as old_run
from train_rule_language import train as old_train

def train():
    data=TRAIN+EXTRA;cv=DictVectorizer();cm=LogisticRegression(C=2,solver='lbfgs',max_iter=800,random_state=42,class_weight='balanced').fit(cv.fit_transform([utterance_features(tokenize(r['text'])) for r in data]),[r['kind'] for r in data]);tv=DictVectorizer();X=[];y=[]
    for r in data:
        ts=tokenize(r['text']);X.extend(token_features(ts,i,r['kind']) for i in range(len(ts)));y.extend(r['tags'])
    tm=LogisticRegression(C=2,solver='lbfgs',max_iter=800,random_state=42,class_weight='balanced').fit(tv.fit_transform(X),y);return cv,cm,tv,tm

def literal(words,conditional=False):
    w=list(words)
    if not w:return None
    if conditional and w[-1] in ('olursa','ise'):w=w[:-1]
    if not w:return None
    if conditional and w[-1].endswith(('ysa','yse')):w[-1]=w[-1][:-3]
    elif conditional and w[-1].endswith(('sa','se')):w[-1]=w[-1][:-2]
    # Ensure explicit negative copula runs through the SAME normalization as
    # its positive counterpart (fix detected by lesson-15 conflict test).
    negative=False
    if w[-1] in ('degil','degildir'):negative=True;w=w[:-1]
    if not w:return None
    if w[-1].endswith(('maz','mez')) and len(w[-1])>=5:negative=not negative;w[-1]=w[-1][:-3]
    elif w[-1].endswith(('ar','er','ir','ur')) and len(w[-1])>=5:w[-1]=w[-1][:-2]
    if len(w)<2 or any(not re.fullmatch(r'\w+',x) for x in w):return None
    return ('!' if negative else '')+' '.join(w)

UNSUPPORTED=re.compile(r'\b(?:veya|yahut|ya da|ancak ve ancak|eger ve ancak|emin degilim|sanki|gorebiliriz|olabilir|olmalidir|olmasi gerekir|olmadikca|disinda|sadece|yalnizca|istisna|duzeltme|yanlis soyledim|vazgectim|iptal et)\b')
def extract(models,s):
    from train_propositions import norm
    d=parse(models,s);k=d['kind'];ts=d['tokens'];tags=d['tags'];text=norm(s)
    # Unsupported disjunction, exclusivity, uncertainty and corrections never
    # become facts or rules. Correction invalidation is handled at dialogue level.
    if UNCERTAIN.search(text) or UNSUPPORTED.search(text):return dict(d,status='unknown')
    if k=='rule':
        if not any(t in ('eger','ise','oldugunda','olursa') or t.endswith(('sa','se')) for t in ts) and 'oldugu zaman' not in text:return dict(d,status='unknown')
        pre=spans(ts,tags,'P');con=spans(ts,tags,'C')
        if not pre or len(con)!=1 or len(pre)>2:return dict(d,status='unknown')
        pp=[literal(p,True) for p in pre];cc=literal(con[0])
        if all(pp) and cc:return dict(d,status='rule',premises=pp,conclusion=cc)
    elif k in ('fact','query'):
        parts=spans(ts,tags,'F' if k=='fact' else 'Q')
        if len(parts)==1:
            q=literal(parts[0])
            if q:return dict(d,status=k,literal=q)
    return dict(d,status='unknown')

def run(models,messages):
    from train_propositions import norm
    facts=[];rules=[];trace=[];answer=None;blocked=False
    for s in messages:
        # No automatic overwrite: ambiguous correction blocks final inference.
        if re.search(r'\b(?:duzeltme|yanlis soyledim|vazgectim|iptal et|onceki bilgi yanlis)\b',norm(s)):blocked=True
        for clause in re.split(r'(?<=[.!?])\s+|\n+',s):
            if not clause.strip():continue
            d=extract(models,clause);trace.append(d);answer=None
            if d['status']=='fact':facts.append(d['literal'])
            elif d['status']=='rule':rules.append((d['premises'],d['conclusion']))
            elif d['status']=='query' and not blocked:answer=query(facts,rules,d['literal'])
    return {'status':answer['status'] if answer else 'unknown','answer':answer,'facts':facts,'rules':rules,'trace':trace,'blocked_correction':blocked}
# New conversational scenarios. Multi-sentence input, negation, retraction,
# disjunction and last-question handling. Fixed before running the evaluation.
FRESH=[
 c('combined statements','supported','Kiler kapalı ise oda güvenli. Kiler kapalı. Buna göre oda güvenli mi?'),
 c('combined chain','supported','Verici açık ise pano etkin. Pano etkin ise gösterge parlak.','Verici açık. O halde gösterge parlak mı?'),
 c('negative conclusion same canonical','conflict','Eğer platform açık ise saha hazır. Eğer çit açık ise saha hazır değil.','Platform açık. Çit açık. Saha hazır mı?'),
 c('two conditions combined','supported','Eğer kabin temiz ve kapak sağlam ise kabin güvenli.','Kabin temiz. Kapak sağlam.','Bu durumda kabin güvenli mi?'),
 c('two conditions missing','unknown','Eğer kabin temiz ve kapak sağlam ise kabin güvenli.','Kabin temiz. Kabin güvenli mi?'),
 c('unsupported disjunction','unknown','Kabin temiz veya kapak sağlam ise kabin güvenli.','Kabin temiz. Kabin güvenli mi?'),
 c('unsupported only-if','unknown','Yalnızca kulübe açık ise saha hazır.','Kulübe açık. Saha hazır mı?'),
 c('conditional reverse order','supported','Gösterge yeşil, eğer düğme basılıysa.','Düğme basılı. Buna göre gösterge yeşil mi?'),
 c('explicit negative predicate','refuted','Kürek dönmez.','Kürek döner mi?'),
 c('negative nominal conflict','conflict','Giriş uygun. Giriş uygun değil.','Giriş uygun mu?'),
 c('uncertain statement','unknown','Giriş uygun olabilir.','Giriş uygun mu?'),
 c('last question different','unknown','Saha açık. Saha açık mı?','Çatı sağlam mı?'),
 c('corrected fact not blindly trusted','unknown','Hat açık. Hat açık mı?','Düzeltme: hat kapalı.','Hat açık mı?'),
 c('unrecognized correction','unknown','Küme hazır. Küme hazır mı?','Yanlış söyledim, küme hazır değil.','Küme hazır mı?'),
 c('conversational fact','supported','Bilgi şu: hava serin.','Hava serin mi?'),
 c('conversational query','supported','Şu bilgi kesin: port etkin.','O halde port etkin mi?'),
 c('verb antecedent','supported','Şaft dönerse sensör açık.','Şaft döner.','Sensör açık mı?'),
 c('negative antecedent','supported','Eğer raf dolu değil ise raf boş.','Raf dolu değil.','Raf boş mu?'),
 c('absence of negative','unknown','Eğer raf dolu değil ise raf boş.','Raf boş mu?'),
 c('no temporal implication','unknown','Kalem hareketi sonrasında ekran açık görüldü.','Kalem hareketi var.','Ekran açık mı?'),
]
if __name__=='__main__':
    m=train();old=old_train();result={'training_sentences':len(TRAIN+EXTRA),'added':len(EXTRA),'tests':{}}
    for name,rs in [('fresh',FRESH),('previous_regression',OLD_CASES)]:
        a=[old_run(old,r['messages']) for r in rs];b=[run(m,r['messages']) for r in rs];result['tests'][name]={}
        for k,out in [('old',a),('new',b)]:
            p=[z['status'] for z in out];y=[r['expected'] for r in rs];z={'correct':sum(a==b for a,b in zip(y,p)),'total':len(y),'wrong_definite':sum(a!=b and b!='unknown' for a,b in zip(y,p)),'predictions':p};result['tests'][name][k]=z;print(name,k,{k:x for k,x in z.items() if k!='predictions'})
        for r,z in zip(rs,b):
            if r['expected']!=z['status']:print('FAIL',name,r['name'],r['expected'],z['status'],z['facts'],z['rules'],[(x['status'],x.get('literal')) for x in z['trace']])
    (Path(__file__).parent/'rule_language_v2_results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
