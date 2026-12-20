"""Strict, stateless conversational presentation requests.

These are read-only edits to the immediately relevant user premises. They
do not supply facts, authorize actions, or rely on prior assistant text.
"""
import re
from .classifier import norm

_PREFIX=r'(?:(?:peki|o zaman|bu durumda|yani),? )?'

def clean_presentation(text):
    if not isinstance(text,str) or not 1<=len(text)<=120:return ''
    if re.search(r'[\n\r:;"/\\@]',text):return ''
    return re.sub(r'\s+',' ',norm(text).strip()).rstrip('?.! ').strip()

def presentation_intent(text):
    q=clean_presentation(text)
    if not q:return None
    q=re.sub('^'+_PREFIX,'',q,count=1)
    if re.fullmatch(r'(?:neden|niye|nicin|sebebi ne|gerekcesi ne|neden boyle|nasil yani|'
                    r'(?:bu |o )?sonuca nasil vardin|nasil (?:bu |o )?sonuca vardin|nasil anladin|nasil cikardin|'
                    r'(?:(?:biraz |daha |biraz daha )?)(?:acikla|aciklar misin)|'
                    r'(?:bunu|sebebini|gerekcesini) (?:acikla|aciklar misin)|'
                    r'daha ayrintili (?:anlat|acikla|anlatir misin|aciklar misin))',q):
        return 'explain'
    if re.fullmatch(r'(?:kisaca|kisa olarak|tek cumleyle|sadece sonucu) '
                    r'(?:soyle|anlat|acikla|soyler misin|anlatir misin|aciklar misin|ver|verir misin)|'
                    r'kisa cevap(?: ver)?|ozetle|kisalt',q):
        return 'brief'
    if re.fullmatch(r'(?:daha )?(?:basit|sade|anlasilir)(?:ce| bir sekilde)? '
                    r'(?:anlat|acikla|soyle|anlatir misin|aciklar misin)|'
                    r'baska (?:bir )?(?:sekilde|turlu) (?:anlat|acikla|anlatir misin)',q):
        return 'simple'
    return None
