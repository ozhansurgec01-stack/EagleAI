"""Conservative detection of current public information."""
import re
from .research_domains import normalize

PUBLIC_TOPICS = re.compile(
    r"\b(?:asgari ucret\w*|emekli maas\w*|"
    r"emekli ayli[kg]\w*|emeklilik sart\w*|"
    r"emeklilik kosul\w*|enflasyon\w*|"
    r"nufus\w*|issizlik\w*|faiz oran\w*|"
    r"akaryakit fiyat\w*|benzin fiyat\w*|"
    r"motorin fiyat\w*|doviz kur\w*|"
    r"memur maas\w*|vergi oran\w*|"
    r"elektrik tarif\w*|dogalgaz tarif\w*)\b"
)

QUESTION = re.compile(
    r"\b(?:ne kadar|kac|hangi|ne oldu|"
    r"ne zaman|ne durumda|son durum|"
    r"degisti mi|artti mi|azaldi mi|"
    r"yukseldi mi|dustu mu|"
    r"guncellendi mi|belirlendi mi)\b"
)

PERSONAL = re.compile(
    r"\b(?:benim|maasim|maasimi|borcum|"
    r"faturam|hesabim|emekli ayligim)\b"
)

HYPOTHETICAL = re.compile(
    r"\b(?:olsaydi|olursa|varsayalim|"
    r"farz edelim|olacagini varsay|"
    r"hesapla|tahmin et|kod yaz|"
    r"siir yaz|hikaye yaz)\b"
)

DEFINITION = re.compile(
    r"\b(?:nedir|ne demek|nasil hesaplanir|"
    r"nasil belirlenir|ne anlama gelir)\b"
)

def needs_current_research(message):
    if not isinstance(message, str):
        return False

    if len(message) > 500:
        return False

    text = normalize(message)

    if not text:
        return False

    if PERSONAL.search(text) or HYPOTHETICAL.search(text):
        return False

    if DEFINITION.search(text):
        numeric_question = bool(
            PUBLIC_TOPICS.search(text)
            and re.search(r"\bnedir\b", text)
            and re.search(
                r"\b(?:zam oran\w*|artis oran\w*|"
                r"guncel|en dusuk|en yuksek|"
                r"aylik enflasyon|yillik enflasyon|"
                r"net asgari ucret|brut asgari ucret)\b",
                text
            )
            and not re.search(
                r"\b(?:ne demek|nasil|ne anlama gelir)\b",
                text
            )
        )
        return numeric_question

    return bool(
        PUBLIC_TOPICS.search(text)
        and QUESTION.search(text)
    )
