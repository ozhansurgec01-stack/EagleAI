"""Bounded breadth-first discovery of Turkish Wikipedia articles."""
import json
import time
import urllib.request
from eagle_wiki_http import open_wiki
import urllib.parse
from collections import deque

def request_members(category, continuation):
    params = dict(action="query",format="json",list="categorymembers",
                  cmtitle=category,cmnamespace="0|14",cmtype="page|subcat",cmlimit=50)
    params.update(continuation)
    req = urllib.request.Request("https://tr.wikipedia.org/w/api.php?"+urllib.parse.urlencode(params),
        headers={"User-Agent":"EagleBrainResearch/1.0 (manual knowledge import)"})
    with open_wiki(req,timeout=20) as response:
        return json.loads(response.read(2000000))

def crawl(category, limit=100, *, max_requests=20, max_depth=2, fetch=request_members, sleep=time.sleep):
    if not 1 <= limit <= 100 or not 1 <= max_requests <= 50 or not 0 <= max_depth <= 3:
        raise ValueError("Invalid crawl bounds")
    root = "Kategori:"+category
    queue = deque([(root,0,{})])
    seen = {root}
    titles = {}
    requests = 0
    while queue and len(titles)<limit and requests<max_requests:
        name,depth,continuation = queue.popleft()
        if requests:
            sleep(5)
        result = fetch(name,continuation)
        requests += 1
        for item in result["query"]["categorymembers"]:
            title = item["title"]
            if item["ns"]==0:
                titles[title]=None
                if len(titles)>=limit:
                    break
            elif item["ns"]==14 and depth<max_depth and title not in seen:
                seen.add(title)
                queue.append((title,depth+1,{}))
        if result.get("continue"):
            queue.appendleft((name,depth,result["continue"]))
    return list(titles)
