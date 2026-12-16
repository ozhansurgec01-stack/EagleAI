"""Conservative property extraction from freshly retrieved encyclopedia text."""
import re
from eagle_spor_niyeti import normalize
from eagle_arastirma_v2 import ansiklopedi_kaynaklari

def property_answer(state, lookup=ansiklopedi_kaynaklari):
    if not state.inherited or state.domain != "research" or not state.topic:
        return None
    q = normalize(state.original).strip(" ?!.")
    if re.fullmatch(r"(?:(?:peki|bir de) )?(?:uzakligi|mesafesi)(?: ne kadar(?:dir)?| kac(?:tir)?)?(?: mesela)?", q):
        kind = "distance"
    elif re.fullmatch(r"(?:(?:peki|bir de) )?ne zaman dogdu", q):
        kind = "birth"
    else:
        return None
    # Reuse a clearly attributed sentence from the preceding answer.
    # Conversation history is not independently authenticated evidence.
    if kind == "birth":
        for sentence in state.previous_assistant.splitlines():
            n = normalize(sentence)
            if not re.match(r"^" + re.escape(normalize(state.topic)) + r"(?=\s|[,:(])", n):
                continue
            if re.search(r"\b\d{1,2}\s+(?:ocak|subat|mart|nisan|mayis|haziran|temmuz|agustos|eylul|ekim|kasim|aralik)\s+\d{4}\b", n) and re.search(r"\b(?:dogdu|dogmus|dunyaya geldi)\b", n):
                return {"ok": True, "answer": "Önceki cevaba göre: " + re.sub(r"\s*\[\d+\]", "", sentence).strip(),
                        "eagle_direct": True, "web_search": False,
                        "research_status": "history_unverified"}
    for row in lookup(state.topic + " hakkında bilgi ver"):
        if not row.get("content_loaded") or not row.get("url", "").startswith("https://tr.wikipedia.org/"):
            continue
        for sentence in re.split(r"(?<=[.!?])\s+(?=[A-ZÇĞİÖŞÜ])|\n+", row.get("snippet", "")[:24000]):
            sentence = " ".join(sentence.split())
            if not 15 <= len(sentence) <= 600:
                continue
            n = normalize(sentence)
            if kind == "distance":
                match = re.search(r"\b(?:dunya|gunes sistemi)\b.{0,100}\b\d+(?:[.,]\d+)?\s+isik\s+yili", n)
                if not match or not re.search(r"uzak|mesafe", n):
                    continue
            else:
                if not re.search(r"\b\d{1,2}\s+(?:ocak|subat|mart|nisan|mayis|haziran|temmuz|agustos|eylul|ekim|kasim|aralik)\s+\d{4}\b", n):
                    continue
                if not re.search(r"\b(?:dogdu|dogmus|dogum|dunyaya geldi)\b", n) and not re.search(r"\(\s*d\.", n):
                    continue
            return {"ok": True, "answer": sentence + "\n\nKaynak: " + row["url"],
                    "eagle_direct": True, "web_search": True,
                    "research_status": "partial", "research_sources": [{"url": row["url"], "independently_verified": False}]}
    return None
