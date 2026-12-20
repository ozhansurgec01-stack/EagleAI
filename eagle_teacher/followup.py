"""Portable learned short-turn classifier with a closed read-only scope."""
import re
from functools import lru_cache
from pathlib import Path
from .classifier import norm,load

@lru_cache(maxsize=1)
def load_model():
    return load(Path(__file__).with_name('followup_weights.json'),'followup_intent')

# Explicit previous exact phrases remain compatible independent of ML.
EXACT_REPEAT={'tekrar soyler misin','cevabin neydi','bir daha soyle','sonucu tekrar soyle'}
EXACT_WHY={'neden','nicin','niye','gerekce neydi'}
EXACT_SOURCE={'kaynaklarini goster','guvenilir kaynaklarini goster','kaynaklari goster',
              'hangi kaynaklardan ogrendin','hangi kaynaklara dayaniyorsun','kaynaklarini belirt',
              'bu bilgiyi nereden ogrendin','kaynaklarini verir misin'}

# Not a general conversational AI. Only these context-only words can enter.
SAFE=set("""tekrar soyle soyler misin musun musunuz misiniz cevabin neydi peki sonuc ne
bir daha yeniden az once demistin cevabi tekrarla cevapla onu bunu anlat cevap verir
nedir son durumda simdi onceki cevabini yinele eder hatirlat sonucunu kez sonucu
yanit hatirlatir yaniti yanitini yanitin neden nicin sebebi gerekcen nasil biliyorsun
neye dayaniyorsun boyle dedin nereden hangi kanita dayaniyor sebebini acikla
gerekcesini dayanagin oyle anladin gore cikardin niye nedeni kaniti gerekce
soyluyorsun kanitin kaynagin kaynaklari kaynagi kaynak kaynaga dayanarak soyledin
bunun dayanagi bu sonuca vardin dogrulamanin verdin kanitini demin yanitla yanitlar
soyledigini soyledigin ver en digeri o hangisi yani ya sonra oteki onun durumu mu
hangisinden bahsediyorsun oburunu sonraki zaman baska digerinden bahset orada onlar
ikincisi olmus diger secenek bununki oburu hangisini biri bunlardan bundan su mi
onceki goster""".split())
WHY=set('neden nicin niye sebebi gerekcen gerekce gerekcesini sebebini nedeni kaniti kanitin dayanagin kanita dayanagi dayaniyor dayaniyorsun kaynak kaynagin kaynagi kaynaga kaynaklari kaynaklar kanitini kanit'.split())
REPEAT=set('tekrar yeniden tekrarla yinele cevap cevabi cevabin cevabini yanit yaniti yanitini yanitin sonuc sonucu sonucunu hatirlat hatirlatir demistin soyledigin soyledigini'.split())
DEICTIC=set('digeri diger oburu oburunu oteki digerinden ikincisi hangisi hangisini hangisinden bununki baska secenek'.split())

def classify_followup(text,*,model=None):
    if not isinstance(text,str) or not 1<=len(text)<=120:return 'other'
    if re.search(r'[\n\r:;"/\\@]',text):return 'other'
    phrase=norm(text).strip()
    if not re.fullmatch(r'[a-z ]+[?.!]?',phrase):return 'other'
    phrase=phrase.rstrip('?.!').strip()
    if phrase in EXACT_SOURCE:return 'why'
    words=phrase.split()
    if not words or len(words)>9 or not set(words)<=SAFE:return 'other'
    if phrase in EXACT_REPEAT:return 'repeat'
    if phrase in EXACT_WHY:return 'why'
    if set(words)&DEICTIC:return 'ambiguous'
    fitted=model or load_model()
    scores=fitted.predict_proba(phrase)
    classes=fitted.c
    probs=dict(zip(classes,scores))
    common=probs.get('why',0)+probs.get('repeat',0)
    reason=set(words)&WHY or any(p in phrase for p in ('neye gore','nasil biliyorsun','nereden biliyorsun'))
    repeat=set(words)&REPEAT or any(p in phrase for p in ('bir kez daha','bir daha'))
    if reason and common>=.55:return 'why'
    if repeat and common>=.6:return 'repeat'
    if probs.get('ambiguous',0)>=.45:return 'ambiguous'
    return 'other'

