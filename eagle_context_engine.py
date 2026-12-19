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
_FOLLOW = re.compile(r"(?:(?:peki|bir de) )?(?:nufusu|baskenti|yuzolcumu|tarihi|iklimi|ekonomisi|dili|para birimi|uzakligi|mesafesi|yuksekligi|uzunlugu|agirligi|sicakligi|yasi|capı|capi)(?: nedir| ne kadardir| ne kadar| neresi| kactir| kac)?(?: mesela)?|(?:(?:peki|bir de) )?ne zaman dogdu")
_TOPIC = re.compile(r"(.+?)\s+(?:hakkinda(?: bilgi(?: ver(?:ir ?misin)?)?)?|ile ilgili bilgi(?: ver)?|anlat|tanit|nedir|kimdir)")

def resolve(message, history=None):
    original = str(message or "").strip()
    unchanged = ContextResult(original, original)
    if not original or not isinstance(history, list):
        return unchanged
    sport = spor_baglam_coz(original, history)
    if sport:
        return ContextResult(original, sport, domain="sports", inherited=True)
    query = normalize(original).strip(" ?!.")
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
        ordinal_reference = re.fullmatch(r"(?:[1-9]\d?(?:[.)]?\s*(?:secenek|numara|siradaki|olan))?|birincisi|ikincisi|ucuncusu|dorduncusu|besincisi|altincisi)", query)
        if (not _FOLLOW.fullmatch(query) and (turns[-1].get("needs_clarification") is True or "hangi anlamini arastirmami istersin" in reply)
                and len(original) <= 180 and not _ACK.fullmatch(query)
                and not _TOPIC.fullmatch(query) and ("?" not in original or ordinal_reference)):
            # Resolve ordinal and literal references against the actual options.
            # Numbered options can be on one line or separate lines.
            option_text = content(turns[-1])
            options = [m.group(1).strip(" ;,.") for m in re.finditer(
                r"(?:^|\s)\d+[.)]\s+(.+?)(?=\s+\d+[.)]\s+|\n|$)",
                option_text, re.M)]
            if not options:
                options = [m.group(1).strip() for line in option_text.splitlines()
                           if (m := re.match(r"^\s*[•*-]\s+(.+)$", line))]
            # Remove the trailing clarification prompt if inline.
            options = [re.split(r"(?i)\s*hangi anlamını araştırmamı istersin", x)[0].strip(" ?!.")
                       for x in options]
            ordinal = {"birincisi": 0, "ikincisi": 1, "ucuncusu": 2,
                       "dorduncusu": 3, "besincisi": 4, "altincisi": 5}
            index = ordinal.get(query)
            numeric = re.fullmatch(r"([1-9]\d?)(?:[.)]?\s*(?:secenek|numara|siradaki|olan))?", query)
            if numeric:
                index = int(numeric.group(1)) - 1
            if index is not None:
                if index >= len(options) or not options[index]:
                    return unchanged
                selected = options[index]
            else:
                key = re.sub(r"\s+olani$", "", query)
                matches = [x for x in options if key and re.search(
                    r"(?<!\w)" + re.escape(key) + r"(?!\w)", normalize(x))]
                selected = matches[0] if len(matches) == 1 else ""
            if selected:
                from eagle_arastirma_v2 import konu_ayir
                subject = konu_ayir(prior)
                # Generic option labels ("oyun nesnesi") alone lose the
                # entity being clarified; preserve both entity and choice.
                resolved_topic = selected
                if subject and not re.search(r"(?<!\w)" + re.escape(normalize(subject)) + r"(?!\w)", normalize(selected)):
                    resolved_topic = f"{subject} {selected}"
                return ContextResult(original, f"{resolved_topic} hakkında bilgi ver",
                                     resolved_topic, "research", True)
            if options or re.search(r"\b(?:nedir|kimdir|nerede|nasil|neden|nicin|hesapla|bugun|yarin|saat)\b", query):
                return unchanged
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
