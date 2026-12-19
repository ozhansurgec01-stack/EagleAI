"""Causal questions cannot be answered using only two scalar quantities.
Guard introduced after the known lesson-8 failure. Fresh challenge below
was not used in operation fitting. It is an explicit abstention policy.
"""
import re,json
from pathlib import Path
from sklearn.feature_extraction import DictVectorizer
from sklearn.linear_model import LogisticRegression
from reasoning_curriculum import TRAIN,FRESH
from train_reasoning import features,reason,train,norm
CAUSAL=re.compile(r'\b(?:neden|nicin|niye|sebep\w*|nedeni\w*|kaynaklani\w*|yol acti\w*|etkiledi\w*)\b')

def guarded(v,m,a,b,q,op):
    if CAUSAL.search(norm(q)):return 'unknown'
    return reason(v,m,a,b,op)[0]

# Same two facts used by contrastive questions, natural differing operations.
CASES=[
 ('Çakıl poşetinde 18 zarf var.','Kum poşetinde 12 zarf var.','Zarf sayısı neden farklı?','unknown'),
 ('Çakıl poşetinde 18 zarf var.','Kum poşetinde 12 zarf var.','Zarf sayısının farkı ne kadar?','6'),
 ('Çimen kabında 5 düğme var.','Koru kabında 9 düğme var.','İki kapta neden aynı sayıda düğme yok?','unknown'),
 ('Çimen kabında 5 düğme var.','Koru kabında 9 düğme var.','Hangi kapta düğme sayısı daha fazla?','koru kabi'),
 ('Ayla kümesinde 4 kaz var.','Emel kümesinde 15 kaz var.','Öteki kümeste niçin bu kadar daha fazla kaz var?','unknown'),
 ('Ayla kümesinde 4 kaz var.','Emel kümesinde 15 kaz var.','İkisinde toplam kaç kaz var?','19'),
 ('Sahil paketinde 9 dosya var.','Kumluk paketinde 9 dosya var.','Eşitliğin sebebi nedir?','unknown'),
 ('Sahil paketinde 9 dosya var.','Kumluk paketinde 9 dosya var.','Dosya sayıları aynı mı?','yes'),
 ('Marmara rafta 9 bardak var.','Ege rafta 6 tabak var.','Bardak farkı kaç?','unknown'),
 ('Hilal çantasının ağırlığı 12 gramdır.','Yaprak çantasının ağırlığı 16 kilogramdır.','Ağırlık farkı ne?','unknown'),
 ('Tuna kutusunda 5 ip var.','Fırat kutusunda 3 ip var.','İp miktarları ne sebeple farklı?','unknown'),
 ('Tuna kutusunda 5 ip var.','Fırat kutusunda 3 ip var.','Hangisi daha az ip içeriyor?','firat kutusu'),
]
if __name__=='__main__':
    v=DictVectorizer();m=LogisticRegression(C=1,solver='lbfgs',max_iter=500,random_state=42).fit(v.fit_transform([features(q) for q,y in TRAIN]),[y for q,y in TRAIN]);pv,pm=train()
    result={}
    for name,items in [('fresh',CASES),('previous_regression',FRESH)]:
        ops=m.predict(v.transform([features(q) for a,b,q,y in items])); old=[];new=[]
        for (a,b,q,y),op in zip(items,ops):old.append(reason(pv,pm,a,b,op)[0]); new.append(guarded(pv,pm,a,b,q,op))
        result[name]={}
        for k,p in [('previous',old),('guarded',new)]:
            y=[r[3] for r in items];v1={'correct':sum(a==b for a,b in zip(y,p)),'total':len(y),'wrong_definite':sum(a!=b and b!='unknown' for a,b in zip(y,p)),'predictions':p};result[name][k]=v1;print(name,k,{k:x for k,x in v1.items() if k!='predictions'})
        for r,p in zip(items,new):
            if r[3]!=p:print('FAIL',r[2],r[3],p)
    (Path(__file__).parent/'reasoning_guard_results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
