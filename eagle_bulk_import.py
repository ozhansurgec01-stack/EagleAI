"""Manual bounded category import; candidates are not verified facts."""
import argparse
import json
import time
import urllib.request
from eagle_wiki_http import open_wiki
import urllib.parse
from eagle_knowledge_import import ingest
from eagle_knowledge_store import KnowledgeStore

def discover(category, limit):
    if not 1 <= limit <= 100:
        raise ValueError("Limit must be 1-100")
    params = dict(action="query", format="json", list="categorymembers",
                  cmtitle="Kategori:"+category, cmnamespace=0,
                  cmtype="page", cmlimit=limit)
    req = urllib.request.Request(
        "https://tr.wikipedia.org/w/api.php?"+urllib.parse.urlencode(params),
        headers={"User-Agent":"EagleBrainResearch/1.0 (manual knowledge import)"})
    with open_wiki(req,timeout=20) as response:
        return [p["title"] for p in json.loads(response.read(2000000))["query"]["categorymembers"]][:limit]

def bulk_import(store, category, limit=50, discover_fn=discover, ingest_fn=ingest, sleep=time.sleep):
    if not 1 <= limit <= 100:
        raise ValueError("Limit must be 1-100")
    titles = list(dict.fromkeys(discover_fn(category,limit)))[:limit]
    total = 0
    for start in range(0,len(titles),20):
        if start:
            sleep(5)
        total += ingest_fn(store,titles[start:start+20])
    return total

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("database")
    p.add_argument("category")
    p.add_argument("--limit",type=int,default=50)
    args = p.parse_args()
    store = KnowledgeStore(args.database)
    before = store.count()
    print("Processed candidates:",bulk_import(store,args.category,args.limit))
    print("New records:",store.count()-before,"Total:",store.count())
