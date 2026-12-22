"""Lesson 63: additional subject-bound, unit-aware research predicates.

The extractor handles vocabulary, not topic facts. It accepts complete
declarative sentences, keeps negations as denials, and does not round
measurements or convert qualifications ('about', ranges) into exact values.
"""
from decimal import Decimal
import re
from . import open_research as r

MEASURES = {
    'height_m': ('height','yuksekligi','tall','yüksekliği'),
    'length_m': ('length','uzunlugu','long','uzunluğu'),
    'width_m': ('width','genisligi','wide','genişliği'),
    'diameter_m': ('diameter','capi','across','çapı'),
    'depth_m': ('depth','derinligi','deep','derinliği'),
    'area_m2': ('area','(?:yuzolcumu|alani)',None,'alanı'),
}
ROLES = {
    'designer': ('designed','tasarlandi','tasarlandı','tasarlayan'),
    'author': ('written','yazildi','yazıldı','yazarı'),
    'builder': ('built','insa edildi','inşa edildi','inşa eden'),
    'inventor': ('invented','icat edildi','icat edildi','mucidi'),
    'founder': ('founded','kuruldu','kuruldu','kurucusu'),
}
MATERIALS = {
    'iron':'demir','steel':'çelik','stone':'taş','wood':'ahşap',
    'glass':'cam','concrete':'beton','brick':'tuğla','copper':'bakır',
    'aluminum':'alüminyum','aluminium':'alüminyum','plastic':'plastik',
}
MAT_TR = {r._clean(v):v for v in MATERIALS.values()}
EN = r'(?:[1-9][0-9]{0,11}|[1-9][0-9]{0,2}(?:,[0-9]{3}){1,3}|0)(?:\.[0-9]{1,3})?'
TR = r'(?:[1-9][0-9]{0,11}|[1-9][0-9]{0,2}(?:\.[0-9]{3}){1,3}|0)(?:,[0-9]{1,3})?'
EN_LENGTH = r'meters?|metres?|kilometers?|kilometres?|km|m'
TR_LENGTH = r'metre|kilometre|km|m'
EN_AREA = r'square meters?|square metres?|square kilometers?|square kilometres?|km2|m2'
TR_AREA = r'metrekare|kilometrekare|km2|m2'


def _metric(value, unit, turkish, area):
    value = value.replace('.','').replace(',','.') if turkish else value.replace(',','')
    number = Decimal(value)
    longer = unit.startswith(('kilo','km','square kilo'))
    scaled = number * (1000000 if area else 1000) if longer else number
    if not 0 < scaled <= 10**15 or scaled != scaled.to_integral_value():
        return None
    return int(scaled)


def _name(passage, text):
    if not r._subject(text) or re.search(r'\b(?:and|ve|or|ile|by|tarafindan|the|a|an)\b',text):
        return None
    original = r._original_phrase(passage,text)
    if not all(w[0].isupper() or w.lower() in ('de','van','von','da','di') for w in original.split()):
        return None
    return r._identity(text), original


def extract(request, passage):
    if not isinstance(passage,str) or not 10<=len(passage)<=400:
        return []
    s=r._sentence(passage)
    if r.BAD.search(s):
        return []
    negative=False
    for a,b in ((' was not ',' was '),(' is not ',' is '),(' does not have ',' has ')):
        if a in s:
            s=s.replace(a,b,1);negative=True;break
    if not negative and s.endswith(' degildir'):
        s=s[:-len(' degildir')];negative=True
    if not negative:
        for a,b in ((' tasarlanmadi',' tasarlandi'),(' yazilmadi',' yazildi'),
                    (' insa edilmedi',' insa edildi'),(' icat edilmedi',' icat edildi'),
                    (' kurulmadi',' kuruldu'),(' yapilmadi',' yapildi')):
            if s.endswith(a):
                s=s[:-len(a)]+b;negative=True;break
    if r.UNCERTAIN.search(s):
        return []
    subject=re.escape(request.subject)
    lead=r'(?:the )?'+subject
    poss=subject+r"'(?:in|nin|un|nun)"
    found=[]
    def add(field,value,display=None):
        found.append((field,value,value if display is None else display,not negative))
    for field,(en,tr,adjective,_) in MEASURES.items():
        area=field=='area_m2'
        enunit=EN_AREA if area else EN_LENGTH
        trunit=TR_AREA if area else TR_LENGTH
        envalue=r'(?P<number>'+EN+r') (?P<unit>'+enunit+r')'
        trvalue=r'(?P<number>'+TR+r') (?P<unit>'+trunit+r')'
        patterns=[(lead+r' has (?:an? |the )?'+en+r' of '+envalue,False),
                  (lead+r"'s "+en+r' is '+envalue,False),
                  (poss+r' '+tr+r' '+trvalue+r"(?:dir|dur|tir|tur|'(?:dir|dur|tir|tur))?",True)]
        if adjective:
            patterns.append((lead+r' (?:is|stands) '+envalue+' '+adjective,False))
        for pat,lang in patterns:
            m=re.fullmatch(pat,s)
            if m:
                value=_metric(m['number'],m['unit'],lang,area)
                if value is not None:add(field,value)
    for field,(en,tr,_,_) in ROLES.items():
        name=r'([a-z]+(?:[ -][a-z]+){1,6})'
        m=re.fullmatch(lead+r' was '+en+r' by '+name,s)
        if not m:m=re.fullmatch(subject+r',? '+name+r' tarafindan '+tr,s)
        if m and (value:=_name(passage,m[1])):
            add(field,*value)
    m=re.fullmatch(lead+r' is made of ('+'|'.join(MATERIALS)+r')',s)
    if m:add('material',MATERIALS[m[1]])
    m=re.fullmatch(subject+r',? ('+'|'.join(re.escape(k) for k in MAT_TR)+r')(?:dan|den|tan|ten) yapil(?:di|mistir)',s)
    if m:add('material',MAT_TR[m[1]])
    m=re.fullmatch(lead+r' has ([1-9][0-9]{0,3}) (?:floors|storeys|stories)',s)
    if not m:m=re.fullmatch(poss+r' ([1-9][0-9]{0,3}) kati (?:vardir|var|bulunur)',s)
    if m:add('floors',int(m[1]))
    return list(dict.fromkeys(found))


def measurement_text(field, value):
    # Preserve the exact normalized value, with a Turkish decimal separator.
    label=MEASURES[field][3]
    area=field=='area_m2'
    divisor=1000000 if area else 1000
    unit='metrekaredir' if area else 'metredir'
    if value>=divisor:
        whole, remainder=divmod(value,divisor)
        display=format(whole,',').replace(',','.')
        if remainder:
            digits=6 if area else 3
            display+=','+str(remainder).zfill(digits).rstrip('0')
        unit='kilometrekaredir' if area else 'kilometredir'
    else:
        display=format(value,',').replace(',','.')
    return label+' '+display+' '+unit
