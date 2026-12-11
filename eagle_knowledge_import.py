"""Explicit, bounded Turkish Wikipedia ingestion into the candidate store."""
import argparse
import json
import urllib.parse
import urllib.request
from eagle_wiki_http import open_wiki
from eagle_knowledge_store import KnowledgeStore

def fetch_pages(titles):
    if not 1 <= len(titles) <= 20:
        raise ValueError("Provide 1-20 titles")
    params = dict(action="query", format="json", formatversion=2,
                  prop="extracts|info|pageprops", inprop="url",
                  exintro=1, explaintext=1, redirects=1,
                  titles="|".join(titles))
    req = urllib.request.Request(
        "https://tr.wikipedia.org/w/api.php?" + urllib.parse.urlencode(params),
        headers={"User-Agent":"EagleBrainResearch/1.0 (manual knowledge import)"})
    with open_wiki(req, timeout=20) as response:
        return json.loads(response.read(2000000))["query"]["pages"]

def ingest(store, titles, fetch=fetch_pages):
    ids = set()
    for page in fetch(titles):
        if page.get("ns") != 0 or "missing" in page or "disambiguation" in page.get("pageprops", {}):
            continue
        title, body, source = (page.get(k, "") for k in ("title","extract","fullurl"))
        url = urllib.parse.urlsplit(source)
        if url.scheme != "https" or url.netloc != "tr.wikipedia.org" or not title.strip() or not body.strip():
            continue
        ids.add(store.put(title, body, source, verified=False))
    return len(ids)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("database")
    parser.add_argument("titles", nargs="+")
    args = parser.parse_args()
    store = KnowledgeStore(args.database)
    print("Candidate records:", ingest(store, args.titles))
    print("Total:", store.count(), "Verified:", len(store.documents()))
