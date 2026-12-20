"""Narrow opt-in live-source adapter. No client URLs or raw private queries."""
import time
import json
from pathlib import Path
from urllib.parse import urljoin
from urllib.error import HTTPError
from html.parser import HTMLParser
import re
from urllib.request import Request, build_opener, HTTPRedirectHandler
from .research import trusted_group,extract

MAX_BYTES=3_000_000
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None

def redirect_target(url,location):
    target=urljoin(url,location)
    group=trusted_group(url)
    return target if group and trusted_group(target)==group else None

def fetch_html(url):
    if not trusted_group(url):return ''
    opener=build_opener(NoRedirect())
    for hop in range(3):
        request=Request(url,headers={'User-Agent':'Mozilla/5.0 (compatible; EagleAI-research/1.0)','Accept':'text/html, text/plain'})
        try:
            response=opener.open(request,timeout=4)
        except HTTPError as exc:
            with exc:
                location=exc.headers.get('Location')
                target=redirect_target(url,location) if location and exc.code in (301,302,303,307,308) else None
            if not target or hop==2:return ''
            url=target
            continue
        with response:
            if response.status!=200 or response.geturl()!=url or not trusted_group(response.geturl()) or response.headers.get_content_type() not in ('text/html','text/plain'):return ''
            data=response.read(MAX_BYTES+1)
            if len(data)>MAX_BYTES:return ''
            return data.decode(response.headers.get_content_charset() or 'utf-8',errors='replace')
    return ''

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
                self.blocks.append(re.sub(r'\s+([,.!?;:])',r'\1',' '.join(' '.join(self.buf).split())));self.buf=[]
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

def discovery_urls(plan):
    # Only addresses are reused. Captured passages/counts never vote live.
    urls=[]
    if (plan.get('entity'),plan.get('property'))==('mars','moon'):
        urls.append('https://science.nasa.gov/mars/moons/')
    try:
        cases=json.loads(Path(__file__).with_name('reviewed_seed.json').read_text())['cases']
        for case in cases:
            if (case['entity'],case['property'])==(plan.get('entity'),plan.get('property')):
                urls.extend(r['url'] for r in case['sources'])
    except (OSError,ValueError,KeyError,TypeError):
        pass
    # Try distinct publishers first, then additional pages.
    first=[];rest=[];groups=set()
    for url in urls:
        group=trusted_group(url)
        if not group:continue
        (rest if group in groups else first).append(url)
        groups.add(group)
    return list(dict.fromkeys(first+rest))

def make_provider(plan,model,*,retrieved_at,searcher=None,fetch=None,budget=24.0,known_urls=None):
    """Only policy-approved publishers and exact full sentences cast votes.
    No captured text, PDF, cross-publisher redirects or auto-persistence.
    Best-effort deadline cannot interrupt a running helper.
    """
    live=searcher is None and fetch is None
    if known_urls is None:known_urls=discovery_urls(plan) if live else []
    searcher=searcher or existing_search;fetch=fetch or fetch_html
    allowed=set(plan.get('queries',[])) if plan.get('status')=='planned' else set()
    seen=set();remaining=6;deadline=time.monotonic()+budget
    def provider(q):
        nonlocal remaining
        if q not in allowed or remaining<=0 or time.monotonic()>=deadline:return []
        out=[];per_group={}
        def read(rows):
            nonlocal remaining
            for r in rows[:12]:
                if remaining<=0 or time.monotonic()>=deadline:break
                if not isinstance(r,dict):continue
                url=r.get('url');group=trusted_group(url)
                if not group or url in seen or per_group.get(group,0)>=2:continue
                seen.add(url);remaining-=1;per_group[group]=per_group.get(group,0)+1
                try:html=fetch(url)
                except Exception as exc:
                    if live:print('[EagleTeacher live]',group,'fetch_error',type(exc).__name__,flush=True)
                    continue
                kept=0;fingerprints=set()
                for text in passages(html):
                    if extract(plan['entity'],plan['property'],text,model) is None:continue
                    fp=' '.join(text.lower().split())
                    if fp in fingerprints:continue
                    fingerprints.add(fp)
                    out.append(dict(url=url,passage=text,reviewed=True,retrieved_at=retrieved_at))
                    kept+=1
                    if kept>=3:break
                if live:print('[EagleTeacher live]',group,'page_read' if html else 'empty_page','accepted',kept,flush=True)
        # Direct publisher pages are tried before potentially slow search.
        read([{'url':u} for u in known_urls])
        if remaining>0 and time.monotonic()<deadline:
            try:rows=searcher(q)
            except Exception:rows=[]
            if isinstance(rows,list):read(rows)
        return out[:12]
    return provider
