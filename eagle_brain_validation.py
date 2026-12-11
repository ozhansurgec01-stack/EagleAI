"""Experimental validation, without changing source approval status."""
import tempfile
import time
from pathlib import Path
from eagle_knowledge_store import KnowledgeStore
from eagle_brain import EagleBrain
from eagle_text_index import TextIndex
from eagle_hybrid_search import HybridSearch

CASES=[
("Güneş ışığından elde edilen enerji","Güneş enerjisi"),
("Maddenin kimyasal özelliklerini taşıyan temel birim","Atom"),
("Üzerinde yaşadığımız gezegen","Dünya"),
("İnsan zekasını taklit eden bilgisayar sistemleri","Yapay zekâ"),
("Elektrik yüklerinin tek yönde akması","Doğru akım"),
("Elektrik akımıyla manyetik alan oluşturan mıknatıs","Elektromıknatıs"),
("Bir cismin ivmelenen referans sisteminde hissettiği görünür kuvvet","Eylemsizlik kuvveti"),
("Sıvıların ve gazların hareketini inceleyen bilim","Akışbilim"),
("Kristal düzeni bulunmayan katı madde","Amorf katı"),
("Evrenin büyük ölçekli yapısını inceleyen bilim dalı","Fiziksel kozmoloji"),
("Güneş sisteminin oluşumunu açıklayan gaz ve toz bulutu kuramı","Bulutsu hipotezi"),
("Atom ölçeğinde yüzey görüntüleyen mikroskop","Atomik kuvvet mikroskobu"),
]

def main():
    root=Path.home()/"eagle-brain-data"
    source=KnowledgeStore(root/"knowledge.sqlite")
    rows=source.candidates()+source.documents()
    titles={r["title"] for r in rows}
    cases=[(q,t) for q,t in CASES if t in titles]
    print("Eligible cases:",len(cases),"/",len(CASES))
    if not cases:
        return
    with tempfile.TemporaryDirectory() as folder:
        p=Path(folder)
        s=KnowledgeStore(p/"experiment.sqlite")
        for r in rows:
            s.put(r["title"],r["body"],r["source"],verified=True)
        idx=TextIndex(p/"fts.sqlite")
        idx.rebuild(s)
        brain=EagleBrain.with_local_e5(s,root/"benchmark-vectors.sqlite")
        for weight in (1.0,2.0,3.0):
            h=HybridSearch(brain,idx,lexical_weight=weight)
            top1=top3=0
            start=time.monotonic()
            for q,t in cases:
                names=[r["title"] for _,r in h.search(q,limit=3)]
                top1+=bool(names and names[0]==t)
                top3+=t in names
                print(weight,t,"=>",names,flush=True)
            print("SUMMARY",weight,"TOP1",top1,"TOP3",top3,"N",len(cases),
                  "mean seconds",round((time.monotonic()-start)/len(cases),3),flush=True)

if __name__=="__main__":
    main()
