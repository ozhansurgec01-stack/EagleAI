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
