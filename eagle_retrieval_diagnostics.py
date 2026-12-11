"""Inspect candidate recall and matching passages without modifying source data."""
import tempfile
from pathlib import Path
from eagle_knowledge_store import KnowledgeStore
from eagle_brain import EagleBrain
from eagle_text_index import TextIndex
from eagle_brain_validation import CASES

def main():
    root=Path.home()/"eagle-brain-data"
    source=KnowledgeStore(root/"knowledge.sqlite")
    with tempfile.TemporaryDirectory() as folder:
        p=Path(folder)
        s=KnowledgeStore(p/"experiment.sqlite")
        for r in source.candidates()+source.documents():
            s.put(r["title"],r["body"],r["source"],verified=True)
        idx=TextIndex(p/"fts.sqlite")
        idx.rebuild(s)
        brain=EagleBrain.with_local_e5(s,root/"benchmark-vectors.sqlite")
        for q,expected in CASES:
            sem=brain.search(q,limit=100)
            lex=idx.search(q,limit=100)
            unique={}
            for d in lex:
                unique.setdefault(d["record_id"],d)
            print("\nQUERY",q,"EXPECTED",expected)
            for name,rows in (("E5",[(score,d) for score,d in sem]),
                              ("FTS",[(d["score"],d) for d in unique.values()])):
                rank=next((i for i,(_,d) in enumerate(rows,1) if d["title"]==expected),None)
                print(name,"expected rank",rank,"top",[(round(score,4),d["title"]) for score,d in rows[:3]])
                if rank is not None:
                    print("Expected passage:",rows[rank-1][1].get("text","")[:300])
            if expected in ("Dünya","Elektromıknatıs"):
                for d in s.documents():
                    if d["title"]==expected:
                        print("Stored intro:",d["body"][:600])
if __name__=="__main__":
    main()
