"""Quote intent gate: a currency word alone inside prose isn't a price query."""
import re
from .classifier import norm

# Whole-turn grammar preserves common short quote requests and conversions.
# No token-only fallback inside unrelated narrative or reasoning questions.
CURRENCY=r'(?:usd|dolar(?:in|i)?|eur|euro(?:nun|yu)?|gbp|sterlin(?:in|i)?|pounds?|doviz(?:leri|in)?)'
MONEY=r'(?:[0-9]+(?:[.,][0-9]+)*\s*)?'+CURRENCY
TIME=r'(?:bugun|bugunku|guncel|su an|simdi|anlik)'
UNIT=r'(?:tl|lira|turk lirasi|try|₺)'
QUOTE=r'(?:kur(?:u|lari)?|fiyat(?:i|lari)?|deger(?:i|leri)?|alis(?: ve satis| satis)?|satis(?: ve alis)?|paritesi)'
ASK=rf'(?:kac(?: {UNIT})?(?: eder| oldu| yapar|dir)?|ne kadar(?: oldu| eder)?|ne oldu)'
REQUEST=r'(?:goster|soyle|ver|getir|nedir|ne kadar|kac|bilgisi)(?:ir misin|ebilir misin)?'

def currency_quote_requested(message):
    if not isinstance(message,str) or not 0<len(message)<=160:return False
    t=norm(message).strip().rstrip('?! .').strip()
    if re.search(r'[\n\r;:?!/\\]',t):return False
    t=re.sub(r'\s+',' ',t)
    t=re.sub(r'^(?:lutfen|bana) ','',t)
    t=re.sub(r' (?:lutfen|tesekkurler)$','',t)
    # One or more named currencies; explicit time or quote vocabulary is
    # optional for an isolated currency name, never for a sentence about it.
    named=rf'{MONEY}(?:\s*(?:,|ve)\s*{MONEY}){{0,2}}'
    return bool(re.fullmatch(
        rf'(?:{TIME} )?(?:{named})(?: {TIME})?(?: (?:{QUOTE})(?: {TIME})?(?: {ASK}| {REQUEST})?| {ASK}| (?:goster|soyle|ver|getir)(?:ir misin|ebilir misin)?)?',
        t)) or bool(re.fullmatch(rf'(?:{TIME} )?{QUOTE} (?:{named})(?: {REQUEST})?',t))
