"""Experimental retrieval benchmark; candidate content is not verified."""
import argparse
import tempfile
import time
from pathlib import Path
from eagle_knowledge_store import KnowledgeStore
from eagle_brain import EagleBrain
from eagle_text_index import TextIndex
from eagle_hybrid_search import HybridSearch

CASES = [
    ("Alternatif akım sistemleriyle tanınan mucit", "Nikola Tesla"),
    ("Türkiye Cumhuriyeti'nin başkenti", "Ankara"),
    ("Bitkilerin ışıkla besin üretmesi", "Fotosentez"),
    ("Kızıl gezegen hangisidir", "Mars"),
    ("Görelilik kuramını geliştiren fizikçi", "Albert Einstein"),
]

def run(source):
    rows = source.candidates()+source.documents()
    with tempfile.TemporaryDirectory() as folder:
        root=Path(folder)
        store=KnowledgeStore(root/"experiment.sqlite")
        for row in rows:
            store.put(row["title"],row["body"],row["source"],verified=True)
        index=TextIndex(root/"fts.sqlite")
        print("Experimental chunks:",index.rebuild(store),flush=True)
        brain=EagleBrain.with_local_e5(store,root/"vectors.sqlite")
        hybrid=HybridSearch(brain,index)
        for cycle in range(2):
            correct=0
            for query,expected in CASES:
                start=time.monotonic()
                results=hybrid.search(query,limit=3)
                titles=[d["title"] for _,d in results]
                correct+=bool(titles and titles[0]==expected)
                print(query, "|",titles,"|",round(time.monotonic()-start,3),"s",flush=True)
            print("Cycle",cycle+1,"Top1",correct,"/",len(CASES),flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("database",type=Path)
    args=p.parse_args()
    if not args.database.is_file():
        p.error("Existing database required")
    run(KnowledgeStore(args.database))
