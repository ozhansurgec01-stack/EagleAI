"""Narrow opt-in live-source adapter. No client URLs or raw private queries."""
import time
import json
from pathlib import Path
from urllib.parse import urljoin
from urllib.error import HTTPError, URLError
from http.client import HTTPException
from html.parser import HTMLParser
import re
from urllib.request import Request, build_opener, HTTPRedirectHandler
from .research import trusted_group,scoped_group,extract,HOSTS,independent_retry_query
from .research_topics import urls_for

MAX_BYTES=3_000_000
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None

def redirect_target(url,location,*,group_for=trusted_group):
    target=urljoin(url,location)
    group=group_for(url)
    return target if group and group_for(target)==group else None

def fetch_html(url,*,group_for=trusted_group,diagnostic=None):
    def fail(reason):
        if diagnostic is not None:
            diagnostic['fetch_reason']=reason
        return ''

    if not group_for(url):
        return fail('policy_rejected')

    opener=build_opener(NoRedirect())

    for hop in range(3):
        request=Request(url,headers={
            'User-Agent':'Mozilla/5.0 (compatible; EagleAI-research/1.0)',
            'Accept':'text/html, text/plain'
        })

        try:
            response=opener.open(request,timeout=4)
        except HTTPError as exc:
            with exc:
                location=exc.headers.get('Location')
                target=redirect_target(
                    url,location,group_for=group_for
                ) if location and exc.code in (301,302,303,307,308) else None

            if not target or hop==2:
                reason={
                    401:'access_denied',
                    403:'access_denied',
                    404:'not_found',
                    410:'not_found',
                    429:'rate_limited',
                }.get(exc.code,'http_error')

                if 500<=exc.code<=599:
                    reason='server_error'
                if exc.code in (301,302,303,307,308):
                    reason='redirect_rejected'

                return fail(reason)

            url=target
            continue

        except (TimeoutError,URLError) as exc:
            reason=getattr(exc,'reason',exc)
            return fail(
                'timeout' if isinstance(reason,TimeoutError)
                else 'network_error'
            )

        try:
            with response:
                if response.status!=200:
                    return fail('http_error')

                if response.geturl()!=url or not group_for(response.geturl()):
                    return fail('policy_rejected')

                if response.headers.get_content_type() not in ('text/html','text/plain'):
                    return fail('content_type_rejected')

                data=response.read(MAX_BYTES+1)

                if len(data)>MAX_BYTES:
                    return fail('size_limit')

                from .html_encoding import decode_html
                html=decode_html(
                    data,
                    response.headers.get_content_charset()
                )
                if not html and data:
                    return fail('encoding_unresolved')

                if not html.strip():
                    return fail('empty_content')

                return html

        except TimeoutError:
            return fail('timeout')
        except (OSError,HTTPException):
            return fail('read_error')

    return fail('redirect_rejected')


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
    # Prioritize article/main content, but preserve its original block order.
    # Sorting paragraphs ahead of list items can reverse textbook sequences.
    blocks = [block for block in parser.blocks if block[1]]
    blocks.extend(block for block in parser.blocks if not block[1])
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
        group=scoped_group(url,plan.get('entity'),plan.get('property'))
        if not group:continue
        (rest if group in groups else first).append(url)
        groups.add(group)
    return list(dict.fromkeys(first+rest))

def make_provider(plan,model,*,retrieved_at,searcher=None,fetch=None,budget=24.0,known_urls=None,diagnostic=False,excluded_groups=()):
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
    # This state belongs to one research request only. Never store failures
    # globally or turn temporary reachability into a permanent blacklist.
    attempts={};evidence_groups=set()
    excluded_groups=frozenset(g for g in excluded_groups if g in HOSTS.values())
    stats=dict(pages_attempted=0,unavailable_pages=0,pages_without_exact_evidence=0,
               pages_with_exact_evidence=0,search_calls=0)
    entity,prop=plan.get('entity'),plan.get('property')
    def report():
        return dict(stats,publisher_groups_attempted=sorted(attempts),
                    groups_with_exact_evidence=sorted(evidence_groups),
                    page_budget=6,budget_exhausted=remaining<=0 or time.monotonic()>=deadline)
    def provider(q):
        nonlocal remaining
        if q not in allowed or remaining<=0 or time.monotonic()>=deadline:return []
        index,excluded=allowed[q]
        if index in used_slots:return []
        used_slots.add(index)
        # Keep two page slots for each remaining query.
        quota=max(0,remaining-2*max(0,2-index))
        if quota<=0:return []
        out=[]
        def available(rows,*,fresh_only=False):
            valid=[];queued=set()
            for order,r in enumerate(rows):
                if not isinstance(r,dict):continue
                url=r.get('url');group=scoped_group(url,entity,prop)
                if not group or group==excluded or group in excluded_groups or url in seen or url in queued:continue
                if attempts.get(group,0)>=2 or (fresh_only and group in attempts):continue
                queued.add(url);valid.append((url,group,order))
            return valid
        def read(rows,*,fresh_only=False):
            nonlocal remaining,quota
            # Recompute after each page. A publisher which has already
            # provided evidence is lower priority than an untried one.
            # Retry other pages only within the request-wide publisher cap.
            while remaining>0 and quota>0 and time.monotonic()<deadline:
                options=available(rows,fresh_only=fresh_only)
                if not options:break
                url,group,_=min(options,key=lambda r:(r[1] in evidence_groups,
                                                       attempts.get(r[1],0),r[2]))
                seen.add(url);remaining-=1;quota-=1
                attempts[group]=attempts.get(group,0)+1
                stats['pages_attempted']+=1
                try:html=fetch(url)
                except Exception as exc:
                    stats['unavailable_pages']+=1
                    if live:print('[EagleTeacher live]',group,'fetch_error',type(exc).__name__,flush=True)
                    continue
                if not isinstance(html,str) or not html.strip():
                    stats['unavailable_pages']+=1
                    if live:print('[EagleTeacher live]',group,'empty_page','accepted',0,flush=True)
                    continue
                kept=0;fingerprints=set()
                try:extracted=passages(html)
                except Exception:extracted=[]
                if diagnostic:
                    noun=plan['property']
                    candidates=[t for t in extracted if plan['entity'].lower() in t.lower() and noun in t.lower()]
                    print('[EagleTeacher diagnostic]',group,'sentences',len(extracted),'candidates',candidates[:4],flush=True)
                for text in extracted:
                    if extract(entity,prop,text,model) is None:continue
                    fp=' '.join(text.lower().split())
                    if fp in fingerprints:continue
                    fingerprints.add(fp)
                    out.append(dict(url=url,passage=text,reviewed=True,retrieved_at=retrieved_at))
                    kept+=1
                    if kept>=3:break
                if kept:
                    stats['pages_with_exact_evidence']+=1
                    evidence_groups.add(group)
                else:stats['pages_without_exact_evidence']+=1
                if live:print('[EagleTeacher live]',group,'page_read','accepted',kept,flush=True)
        direct=[{'url':u} for u in known_urls[:24]]
        # First try direct pages from genuinely untried publishers. If
        # direct addresses can only repeat a group, search for new ones
        # before spending the remaining slots. Then consider second pages.
        read(direct,fresh_only=True)
        if remaining>0 and quota>0 and time.monotonic()<deadline:
            stats['search_calls']+=1
            try:rows=searcher(q)
            except Exception:rows=[]
            if not isinstance(rows,list):rows=[]
            read(direct+rows[:12])
        return out[:12]
    provider.report=report
    return provider
