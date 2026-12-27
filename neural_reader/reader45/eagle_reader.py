"""EagleAI learned numeric relation reader + unchanged lesson-43 reader."""
import argparse,json
from pathlib import Path
from .reader43_runtime import EagleReader as Reader43
from .relation45 import load_relation
class EagleReader:
    def __init__(self,root="."):
        root=Path(root)
        self.old=Reader43(root)
        here=Path(__file__).resolve().parent
        self.relation=load_relation(self.old.codec,here/"relation45_candidate.npz",
          root/"brain_lesson16.npz",root/"tokenizer_v2.json",here/"reader43_candidate.npz")
    def answer(self,context,question):
        if not isinstance(context,str) or not isinstance(question,str):raise TypeError("Metin ve soru metin olmalidir.")
        c=self.old.codec.words(context);q=self.old.codec.words(question)
        if not c or not q or len(context)>12000 or len(question)>4000 or len(c)>256 or len(q)>96:
            return {"answer":None,"status":"invalid_or_too_long"}
        use,answer,score=self.relation.answer(context,question)
        if not use:
            result=self.old.answer(context,question);result["reader"]="lesson43";return result
        return {"answer":answer,"status":"span_found" if answer is not None else "no_span",
                "reader":"relation45","evidence_score":round(score,6)}
def cli():
    p=argparse.ArgumentParser(description="EagleAI yerel iliski okuyucu")
    p.add_argument("--root",default=".");p.add_argument("--context");p.add_argument("--question")
    a=p.parse_args();reader=EagleReader(a.root)
    if a.context is not None or a.question is not None:
        if a.context is None or a.question is None:p.error("--context ve --question birlikte kullanilmali")
        print(json.dumps(reader.answer(a.context,a.question),ensure_ascii=False));return
    print("EAGLEAI YEREL OKUYUCU 45. Bos metinle cik.")
    while True:
        try:
            c=input("Metin: ")
            if not c.strip():break
            q=input("Soru: ")
            result=reader.answer(c,q)
            print("Cevap:",result["answer"] if result["answer"] is not None else "Metinde cevap bulunamadi.")
        except (EOFError,KeyboardInterrupt):break
if __name__=="__main__":cli()
