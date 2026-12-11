"""Request-scoped conversation context, without shared mutable state."""
import re
from dataclasses import dataclass
from eagle_spor_niyeti import normalize, spor_baglam_coz

@dataclass(frozen=True)
class ContextResult:
    original: str
    resolved: str
    topic: str = ""
    domain: str = ""
    inherited: bool = False

_ACK = re.compile(r"(?:evet|hayir|tamam|olur|peki|tesekkurler|devam(?: et| edelim)?)")
_FOLLOW = re.compile(r"(?:(?:peki|bir de) )?(?:nufusu|baskenti|yuzolcumu|tarihi|iklimi|ekonomisi|dili|para birimi)(?: nedir| ne kadar| neresi| kac)?")
_TOPIC = re.compile(r"(.+?)\s+(?:hakkinda(?: bilgi(?: ver(?:ir misin)?)?)?|ile ilgili bilgi(?: ver)?|anlat|tanit|nedir|kimdir)")

def resolve(message, history=None):
    original = str(message or "").strip()
    unchanged = ContextResult(original, original)
    if not original or not isinstance(history, list):
        return unchanged
    sport = spor_baglam_coz(original, history)
    if sport:
        return ContextResult(original, sport, domain="sports", inherited=True)
    query = normalize(original).strip(" ?!.")
    # Independent requests must not be consumed by a pending clarification.
    if (re.search(r"\b(?:bugun|yarin|dun|saat|tarih|takvim)\b", query)
            or re.search(r"\b(?:kac|ne kadar|hesapla|donustur)\b", query)
            or re.search(r"\b(?:nedir|kimdir|nerede|nasil|neden|nicin)\b", query)):
        if not _FOLLOW.fullmatch(query):
            return unchanged
    # Only inherit a clarification from the immediately preceding exchange.
    turns = [dict(x, role="assistant") if x.get("role") == "model" else x
             for x in history[-20:] if isinstance(x, dict)]
    def content(item):
        return str(item.get("text", item.get("content", "")) or "").strip()
    if turns and turns[-1].get("role") == "user" and normalize(content(turns[-1])).strip(" ?!.") == query:
        turns.pop()
    if len(turns) >= 2 and turns[-1].get("role") == "assistant" and turns[-2].get("role") == "user":
        reply = normalize(content(turns[-1]))
        prior = content(turns[-2])
        if ((turns[-1].get("needs_clarification") is True or "hangi anlamini arastirmami istersin" in reply)
                and len(original) <= 180 and not _ACK.fullmatch(query)
                and not _TOPIC.fullmatch(query) and "?" not in original):
            # Resolve a reference against the actual preceding option list.
            options = [m.group(1).strip() for line in content(turns[-1]).splitlines()
                       if (m := re.match(r"^\s*(?:[•*-]|\d+[.)])\s+(.+)$", line))]
            ordinal = {"birincisi":0, "ikincisi":1, "ucuncusu":2, "dorduncusu":3,
                       "besincisi":4, "altincisi":5}
            index = ordinal.get(query)
            selected = options[index] if index is not None and index < len(options) else ""
            if not selected and options:
                key = re.sub(r"\s+olani$", "", query)
                matches = [x for x in options if key and re.search(r"(?<!\w)"+re.escape(key)+r"(?!\w)", normalize(x))]
                if len(matches) == 1:
                    selected = matches[0]
            if selected:
                return ContextResult(original, f"{selected} hakkında bilgi ver", selected, "research", True)
            from eagle_arastirma_v2 import konu_ayir
            subject = konu_ayir(prior)
            if subject:
                detail = "" if query in {"arastirma", "arastir", "aciklama", "acikla"} else original
                if detail:
                    return ContextResult(original, f"{subject} {detail} hakkında bilgi ver", subject, "research", True)
                return ContextResult(original, f"{subject} hakkında bilgi ver", subject, "research", True)
    if not _FOLLOW.fullmatch(query):
        return unchanged
    for item in reversed(history[-20:]):
        if not isinstance(item, dict) or item.get("role") != "user":
            continue
        prior = str(item.get("text", item.get("content", "")) or "").strip()
        norm = normalize(prior).strip(" ?!.")
        if not norm or norm == query or _ACK.fullmatch(norm) or _FOLLOW.fullmatch(norm):
            continue
        match = _TOPIC.fullmatch(norm)
        if not match:
            return unchanged
        topic = prior[:len(match.group(1))].strip()
        if not topic or len(topic) > 90:
            return unchanged
        return ContextResult(original, f"{topic} {original}", topic, "research", True)
    return unchanged


def match_status(payload, match):
    from datetime import datetime, timezone
    header = payload.get("header") or {}
    competitions = header.get("competitions") or []
    competition = competitions[0] if competitions else {}
    status = competition.get("status") or {}
    kind = status.get("type") or {}
    state = kind.get("state")
    clock = str(status.get("displayClock") or "").strip()
    if kind.get("completed") or state == "post":
        result = "Maç sona erdi."
    elif state == "pre":
        result = "Maç henüz başlamadı."
    elif state == "in":
        try:
            start = datetime.fromisoformat(str(competition.get("date")).replace("Z", "+00:00"))
            age = (datetime.now(timezone.utc) - start).total_seconds()
            fresh = 0 <= age <= 4 * 3600
        except (ValueError, TypeError):
            fresh = False
        if not fresh:
            result = "Canlı maç durumu güncel olarak doğrulanamadı."
        elif "HALFTIME" in str(kind.get("name", "")).upper():
            result = "Devre arası."
        elif re.fullmatch(r"[0-9]{1,3}['′]?(?:\s*\+\s*[0-9]{1,2}['′]?)?", clock):
            result = "Maç dakikası: " + clock
        else:
            result = "Maç devam ediyor; dakika doğrulanamadı."
    else:
        result = "Maç durumu doğrulanamadı."
    return f"{match['ev']} - {match['deplasman']}\n{result}\nKaynak: ESPN"
