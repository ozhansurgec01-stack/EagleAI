"""Optional bridge to EagleAI's existing search_web and bounded source reading.
Not invoked on import; default source review false. No query outside the
approved public plan is sent, and untrusted URL results are not fetched.
"""
from html.parser import HTMLParser
import re
from urllib.request import Request, build_opener, HTTPRedirectHandler
from research_count_v3 import trusted_group
MAX_BYTES=1_000_000
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None
def fetch_html(url):
    if not trusted_group(url):return ''
    opener=build_opener(NoRedirect())
    request=Request(url,headers={'User-Agent':'EagleAI-research-lab/1.0','Accept':'text/html, text/plain'})
    with opener.open(request,timeout=4) as response:
        if response.status!=200 or not trusted_group(response.geturl()) or response.headers.get_content_type() not in ('text/html','text/plain'):return ''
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
    # Retain full sentences; never drop caveat after a comma merely to match.
    return [s.strip() for b in blocks for s in re.split(r'(?<=[.!?])\s+',b) if 10<=len(s.strip())<=600][:120]
def source_provider(approved_plan,searcher,*,fetch=fetch_html,reviewer=None,retrieved_at):
    allowed=set(approved_plan.get('queries',[])) if approved_plan.get('status')=='planned' else set()
    seen_pages=set();remaining=6
    def provider(q):
        nonlocal remaining
        if q not in allowed:return []
        candidates=searcher(q)
        if not isinstance(candidates,list):return []
        out=[]
        for row in candidates[:12]:
            if remaining<=0:break
            if not isinstance(row,dict):continue
            url=row.get('url')
            if not trusted_group(url) or url in seen_pages:continue
            seen_pages.add(url);remaining-=1
            try:
                html=fetch(url)
                for passage in passages(html):
                    approved=bool(reviewer and reviewer(url,passage) is True)
                    out.append(dict(url=url,passage=passage,reviewed=approved,retrieved_at=retrieved_at))
            except Exception:continue
        return out[:40]
    return provider
def eagle_existing_search(query):
    """Optional integration only; imported lazily on the user's runtime."""
    from eagle_derin_arastirma import search_web
    return search_web(query,[],limit=12,locale_override='en-US')
