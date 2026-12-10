"""Multilingual fallback; original evidence retained, translations provisional."""
import os
import time
import requests
from eagle_arastirma_motoru_v5 import topic
from eagle_anlati_sentez import translate_online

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
        query, ok = translate(name, deadline, "tr", "en")
        if not ok:
            return None
        response = get("https://en.wikipedia.org/w/api.php", params={
            "action":"query", "format":"json", "generator":"search",
            "gsrsearch":query, "gsrlimit":3, "prop":"extracts|info|pageprops",
            "exintro":1, "explaintext":1, "inprop":"url",
        }, headers={"User-Agent":"EagleAI/7 research"}, timeout=5)
        response.raise_for_status()
        pages = list(response.json().get("query", {}).get("pages", {}).values())
        # Search ranking alone cannot establish entity identity.
        exact = [p for p in pages if p.get("title","").casefold() == query.casefold()
                 and "disambiguation" not in p.get("pageprops", {})]
        if len(exact) != 1:
            return None
        page = exact[0]
        import re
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
