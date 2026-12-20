"""Narrow opt-in live-source adapter. No client URLs or raw private queries."""
import time
import json
from pathlib import Path
from urllib.parse import urljoin
from urllib.error import HTTPError
from html.parser import HTMLParser
import re
from urllib.request import Request, build_opener, HTTPRedirectHandler
from .research import trusted_group,extract,HOSTS,independent_retry_query
from .research_topics import urls_for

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
    # Real publisher pages have large navigation menus, optional closing
    # list tags and nested headings. Never let these bury article paragraphs.
    forbidden={'script','style','noscript','template','nav','footer'}
    block_tags={'p','li','td','h1','h2','h3','h4','dt','dd'}
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.skip=[];self.main=0;self.active=None;self.buf=[];self.blocks=[]
    def flush(self):
        if self.active:
            tag,in_main=self.active
            text=re.sub(r'\s+([,.!?;:])',r'\1',' '.join(' '.join(self.buf).split()))
            if text:self.blocks.append((tag,in_main,text))
        self.active=None;self.buf=[]
    def handle_starttag(self,tag,attrs):
        if tag in self.forbidden:
            self.flush();self.skip.append(tag);return
        if self.skip:return
        if tag in ('main','article'):
            self.flush();self.main+=1
        if tag in self.block_tags:
            self.flush();self.active=(tag,self.main>0)
    def handle_endtag(self,tag):
        if self.skip:
            if tag==self.skip[-1]:self.skip.pop()
            return
        if tag in ('main','article'):
            self.flush();self.main=max(0,self.main-1)
        elif self.active and tag==self.active[0]:
            self.flush()
    def handle_data(self,data):
        if self.active and not self.skip:self.buf.append(data)

def passages(html):
    if not isinstance(html,str) or len(html)>MAX_BYTES:return []
    parser=Blocks();parser.feed(html);parser.close();parser.flush()
    blocks=sorted(parser.blocks,key=lambda b:(not b[1],b[0]!='p'))
    texts=[b[2] for b in blocks] or ([html] if '<' not in html else [])
    return [s.strip() for b in texts for s in re.split(r'(?<=[.!?])\s+',b) if 10<=len(s.strip())<=600][:1000]

def existing_search(query):
    from eagle_derin_arastirma import search_web
    return search_web(query,[],limit=12,locale_override='en-US')

def discovery_urls(plan):
    # Only addresses are reused. Captured passages/counts never vote live.
    urls=urls_for(plan.get('entity'),plan.get('property'))
    if (plan.get('entity'),plan.get('property'))==('mars','moon'):
        urls.append('https://science.nasa.gov/mars/moons/')
    # Publisher URL templates for already supported public shape entities.
    # Only addresses: no pre-populated answers or source excerpts.
    if plan.get('property')=='side' and plan.get('entity') in ('triangle','hexagon','octagon'):
        entity=plan['entity']
        urls.extend(['https://mathworld.wolfram.com/'+entity.title()+'.html',
                     'https://www.mathsisfun.com/'+('triangle.html' if entity=='triangle' else 'geometry/'+entity+'.html')])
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

def make_provider(plan,model,*,retrieved_at,searcher=None,fetch=None,budget=24.0,known_urls=None,diagnostic=False):
    """Only policy-approved publishers and exact full sentences cast votes.
    No captured text, PDF, cross-publisher redirects or auto-persistence.
    Best-effort deadline cannot interrupt a running helper.
    """
    live=searcher is None and fetch is None
    if known_urls is None:known_urls=discovery_urls(plan) if live else []
    searcher=searcher or existing_search;fetch=fetch or fetch_html
    queries=plan.get('queries',[]) if plan.get('status')=='planned' else []
    allowed={q:(index,None) for index,q in enumerate(queries)}
    for group in set(HOSTS.values()):
        variant=independent_retry_query(plan,group)
        if variant:allowed[variant]=(2,group)
    seen=set();used_slots=set();remaining=6;deadline=time.monotonic()+budget
    def provider(q):
        nonlocal remaining
        if q not in allowed or remaining<=0 or time.monotonic()>=deadline:return []
        index,excluded=allowed[q]
        if index in used_slots:return []
        used_slots.add(index)
        # Reserve capacity for later attempts instead of spending every
        # request on the first publisher or the first search result page.
        quota=max(0,remaining-2*max(0,2-index))
        if quota<=0:return []
        out=[];per_group={}
        def read(rows):
            nonlocal remaining,quota
            first=[];rest=[];groups=set()
            for r in rows[:12]:
                if not isinstance(r,dict):continue
                url=r.get('url');group=trusted_group(url)
                if not group or group==excluded or url in seen:continue
                (rest if group in groups else first).append(r)
                groups.add(group)
            for r in first+rest:
                if remaining<=0 or quota<=0 or time.monotonic()>=deadline:break
                if not isinstance(r,dict):continue
                url=r.get('url');group=trusted_group(url)
                if not group or group==excluded or url in seen or per_group.get(group,0)>=2:continue
                seen.add(url);remaining-=1;quota-=1;per_group[group]=per_group.get(group,0)+1
                try:html=fetch(url)
                except Exception as exc:
                    if live:print('[EagleTeacher live]',group,'fetch_error',type(exc).__name__,flush=True)
                    continue
                kept=0;fingerprints=set()
                extracted=passages(html)
                if diagnostic:
                    noun=plan['property']
                    candidates=[t for t in extracted if plan['entity'].lower() in t.lower() and noun in t.lower()]
                    print('[EagleTeacher diagnostic]',group,'sentences',len(extracted),'candidates',candidates[:4],flush=True)
                for text in extracted:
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
        if remaining>0 and quota>0 and time.monotonic()<deadline:
            try:rows=searcher(q)
            except Exception:rows=[]
            if isinstance(rows,list):read(rows)
        return out[:12]
    return provider

