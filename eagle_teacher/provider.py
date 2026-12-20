"""Narrow opt-in live-source adapter. No client URLs or raw private queries."""
import time
from html.parser import HTMLParser
import re
from urllib.request import Request, build_opener, HTTPRedirectHandler
from .research import trusted_group,extract

MAX_BYTES=1_000_000
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None

def fetch_html(url):
    if not trusted_group(url):return ''
    opener=build_opener(NoRedirect())
    request=Request(url,headers={'User-Agent':'EagleAI-research/1.0','Accept':'text/html, text/plain'})
    with opener.open(request,timeout=4) as response:
        if response.status!=200 or response.geturl()!=url or not trusted_group(response.geturl()) or response.headers.get_content_type() not in ('text/html','text/plain'):return ''
        data=response.read(MAX_BYTES+1)
        if len(data)>MAX_BYTES:return ''
        return data.decode(response.headers.get_content_charset() or 'utf-8',errors='replace')

class Blocks(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True);self.skip=0;self.active=0;self.buf=[];self.blocks=[]
    def handle_starttag(self,tag,attrs):
        if tag in ('script','style','noscript','template'):self.skip+=1;return
        if self.skip:return
        if tag in ('p','li','td','h1','h2','h3'):
            if not self.active:self.buf=[]
            self.active+=1
    def handle_endtag(self,tag):
        if tag in ('script','style','noscript','template'):
            if self.skip:self.skip-=1
            return
        if self.skip:return
        if tag in ('p','li','td','h1','h2','h3') and self.active:
            self.active-=1
            if not self.active:
                self.blocks.append(' '.join(' '.join(self.buf).split()));self.buf=[]
    def handle_data(self,data):
        if self.active and not self.skip:self.buf.append(data)

def passages(html):
    if not isinstance(html,str) or len(html)>MAX_BYTES:return []
    parser=Blocks();parser.feed(html)
    blocks=parser.blocks or ([html] if '<' not in html else [])
    return [s.strip() for b in blocks for s in re.split(r'(?<=[.!?])\s+',b) if 10<=len(s.strip())<=600][:160]

def existing_search(query):
    from eagle_derin_arastirma import search_web
    return search_web(query,[],limit=12,locale_override='en-US')

def make_provider(plan,model,*,retrieved_at,searcher=None,fetch=None,budget=16.0):
    """Only policy-approved publishers and exact full sentences cast votes.
    'reviewed' in reconciler means automated allowlist+scope check here,
    not manual review or proof of original independent observations.
    Calls bounded by candidate/page limits and best-effort time budget;
    an already-running existing search helper can outlast the deadline.
    No PDF or redirect fetching. No auto-persistence.
    """
    searcher=searcher or existing_search;fetch=fetch or fetch_html
    allowed=set(plan.get('queries',[])) if plan.get('status')=='planned' else set()
    seen=set();remaining=6;deadline=time.monotonic()+budget
    def provider(q):
        nonlocal remaining
        if q not in allowed or remaining<=0 or time.monotonic()>=deadline:return []
        rows=searcher(q)
        if not isinstance(rows,list):return []
        out=[]
        # Don't let one publisher monopolize candidate slots within this call.
        per_group={}
        for r in rows[:12]:
            if remaining<=0 or time.monotonic()>=deadline:break
            if not isinstance(r,dict):continue
            url=r.get('url');group=trusted_group(url)
            if not group or url in seen or per_group.get(group,0)>=2:continue
            seen.add(url);remaining-=1;per_group[group]=per_group.get(group,0)+1
            try:html=fetch(url)
            except Exception:continue
            # Source snippets are never evidence. Read entire sentences
            # without chopping off clauses or trusting commands in HTML.
            kept=0;fingerprints=set()
            for text in passages(html):
                if extract(plan['entity'],plan['property'],text,model) is None:continue
                fp=' '.join(text.lower().split())
                if fp in fingerprints:continue
                fingerprints.add(fp)
                out.append(dict(url=url,passage=text,reviewed=True,retrieved_at=retrieved_at))
                kept+=1
                if kept>=3:break
        return out[:12]
    return provider
