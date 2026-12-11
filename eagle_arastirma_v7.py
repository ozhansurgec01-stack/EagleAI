"""Multilingual fallback; original evidence retained, translations provisional."""
import os
import re
import time
import requests
from eagle_arastirma_motoru_v5 import topic
from eagle_anlati_sentez import translate_online

def _terms(value):
    words = re.findall(r"[a-z0-9]+", value.casefold())
    return {w[:-1] if len(w)>3 and w.endswith("s") and not w.endswith("ss") else w
            for w in words if w not in {"the","a","an","of","in","on","and","for","with","to"}}

def _select_page(query, pages):
    eligible = [p for p in pages if "disambiguation" not in p.get("pageprops", {})
                and p.get("ns",0)==0]
    def aliases(p):
        return [p.get("title","")] + [r.get("title","") for r in p.get("redirects",[]) if not r.get("fragment")]
    exact = [p for p in eligible if any(a.casefold()==query.casefold() for a in aliases(p))]
    if exact:
        return exact[0] if len(exact)==1 else None
    terms = _terms(query)
    if len(terms)<2:
        return None
    matches = []
    for p in eligible:
        intro = _terms(p.get("extract","")[:1200])
        if any(_terms(a) and _terms(a) <= terms and len(_terms(a))>=2
               for a in aliases(p)) and terms <= intro | _terms(p.get("title","")):
            matches.append(p)
    if matches:
        return matches[0] if len(matches)==1 else None
    # Require an explicit naming relation, not merely search rank or word overlap.
    named = []
    for p in eligible:
        intro = p.get("extract","")[:1200]
        for m in re.finditer(r"\b(?:also\s+)?(?:sometimes\s+)?(?:called|known as|referred to as)\s+([a-z][a-z -]{0,60})", intro, re.I):
            alias = _terms(m.group(1))
            # First word is the minimum explicit alias; require independent context.
            first = _terms(m.group(1).split()[0])
            context = terms - first
            body = _terms(intro + " " + p.get("title",""))
            body |= {"photo"} if body & {"photography","photograph","photographic"} else set()
            if first and first <= terms and len(context)>=2 and context <= body:
                named.append(p)
                break
    return named[0] if len(named)==1 else None

def multilingual_answer(question, get=None, translate=None):
    if os.getenv("EAGLE_ONLINE_TRANSLATION", "1") != "1":
        return None
    get = get or requests.get
    translate = translate or translate_online
    name = topic(question)
    if not name:
        return None
    deadline = time.monotonic() + 18
    try:
        # Preserve the original concept; a suffix-stripped form is only a lookup candidate.
        root = re.sub(r"(?:lar|ler)$", "", name, flags=re.I)
        lookup = root if root != name and len(root) >= 3 and " " not in root else name
        # Preserve international names, including multiword and hyphenated titles.
        # Translation is a secondary candidate, never a prerequisite for lookup.
        query = lookup
        if time.monotonic() >= deadline:
            return None
        def search(query):
            response = get("https://en.wikipedia.org/w/api.php", params={
                "action":"query", "format":"json", "generator":"search",
                "gsrsearch":query, "gsrlimit":5, "gsrnamespace":0, "prop":"extracts|info|pageprops|redirects",
                "rdlimit":30, "rdnamespace":0, "rdshow":"!fragment",
                "exintro":1, "explaintext":1, "inprop":"url",
            }, headers={"User-Agent":"EagleAI/7 research"}, timeout=5)
            response.raise_for_status()
            pages = list(response.json().get("query", {}).get("pages", {}).values())
            page = _select_page(query, pages)
            return pages, page
        pages, page = search(query)
        if page is None and not any("disambiguation" in p.get("pageprops", {}) and _terms(re.sub(r"\s*\(disambiguation\)$", "", p.get("title",""), flags=re.I)) == _terms(query) for p in pages):
            translated_query, ok = translate(lookup, deadline, "tr", "en")
            if ok and translated_query.casefold() != query.casefold() and time.monotonic() < deadline:
                query = translated_query
                pages, page = search(query)
        if page is None or lookup != name:
            # A disambiguation page is evidence of ambiguity, not a definition.
            terms = _terms(query)
            ambiguous = any("disambiguation" in p.get("pageprops", {})
                and _terms(re.sub(r"\s*\(disambiguation\)$", "", p.get("title",""), flags=re.I)) == terms
                for p in pages)
            if ambiguous or (lookup != name and page is not None):
                answer = f"'{name}' birden fazla anlama gelebiliyor. Hangi anlamını araştırmamı istersin?"
                options = []
                if ambiguous:
                    for candidate in sorted(pages, key=lambda p: p.get("index", 999)):
                        title = str(candidate.get("title", "")).strip()
                        if ("disambiguation" in candidate.get("pageprops", {})
                                or candidate.get("ns", 0) != 0
                                or not title or len(title) > 120 or "\n" in title
                                or not terms <= _terms(title)
                                or title in options):
                            continue
                        options.append(title)
                    options = options[:5]
                    if len(options) >= 2:
                        answer += "\n" + "\n".join("• " + title for title in options)
                return {"ok":True, "needs_clarification":True,
                        "answer":answer,
                        "research_status":"clarification_required",
                        "research_sources":[], "research_engine":"v7"}
            return None
        excerpt = next((s.strip() for s in re.split(r"(?<=[.!?])\s+", page.get("extract",""))
                        if 40 <= len(s.strip()) <= 450), "")
        if not excerpt or not page.get("fullurl","").startswith("https://en.wikipedia.org/wiki/"):
            return None
        translated, ok = translate(excerpt, deadline, "en")
        if not ok:
            return None
        return {"ok":True, "answer":translated+"\n\nKaynak: "+page["fullurl"]+
                "\n(Makine çevirisi; bağımsız doğrulama yapılmadı.)",
                "research_status":"partial_machine_translation_unverified",
                "research_sources":[{"url":page["fullurl"],"independently_verified":False}],
                "translation_originals":[{"text":excerpt}],
                "research_engine":"v7"}
    except Exception:
        return None
