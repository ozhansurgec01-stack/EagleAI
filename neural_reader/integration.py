"""Bounded local neural reading integration."""
import re
from pathlib import Path
from functools import lru_cache

ROOT = Path(__file__).resolve().parent

@lru_cache(maxsize=1)
def get_reader():
    from .reader45.eagle_reader import EagleReader
    return EagleReader(ROOT)

def split_request(message):
    if not isinstance(message, str):
        return None

    if len(message) > 16000:
        return None

    message = message.strip()

    # Multiple questions belong to the existing engine.
    if message.count("?") != 1:
        return None


    explicit = re.fullmatch(
        r"Metin\s*:\s*(.+?)\s*Soru\s*:\s*(.+)",
        message, re.I | re.S
    )

    if explicit:
        context, question = explicit.groups()
    else:
        parts = re.split(
            r"(?<=[.!])\s+", message
        )
        if len(parts) < 2:
            return None
        context = " ".join(parts[:-1])
        question = parts[-1]

    context = context.strip()
    question = question.strip()

    if not question.endswith("?"):
        return None

    if not re.search(r"\bkaç\b", question, re.I):
        return None

    if not re.search(r"\d", context):
        return None

    if re.search(
        r"\b(toplam\w*|fark\w*|fazla|eksik|"
        r"ortalama|çarp\w*|böl\w*|kalan|"
        r"birlikte|ve|en|oran\w*|yüzde)\b",
        question, re.I
    ):
        return None

    if re.search(
        r"\b(sil|kaydet|hatırla|çalıştır|"
        r"güncelle|komut|araştır)\b",
        message, re.I
    ):
        return None

    return context, question

def maybe_answer(message):
    parts = split_request(message)
    if parts is None:
        return None

    result = get_reader().answer(*parts)

    reader = result.get("reader")

    if reader == "lesson43":
        answer = result.get("answer")
        if result.get("status") != "span_found":
            return None
        if not isinstance(answer, str):
            return None
        if not re.fullmatch(r"\d+", answer.strip()):
            return None
    elif reader != "relation45":
        return None

    status = result.get("status")

    if status not in ("span_found", "no_span"):
        return None

    answer = result.get("answer")

    if answer is None:
        answer = "Verilen metinde bu sorunun cevabı bulunamadı."

    return {
        "ok": True,
        "answer": str(answer),
        "eagle_direct": True,
        "web_search": False,
        "reasoning_version": "neural_reader45",
        "neural_reader": True,
        "neural_backend": reader,
        "neural_status": status,
        "place_gallery": True,
        "media_images": {"images": []}
    }
