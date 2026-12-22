"""Lesson 64: bounded deductions from already attributed research claims.

These are calculations on reported premises, never new independent evidence.
Only displayed, non-disputed fields are used; no causal or semantic leap.
"""
AGREEMENT = 'two_publisher_typed_agreement'
YEAR_PAIRS = (
    ('built','opened','inşa','açılış'),
    ('completed','opened','tamamlanma','açılış'),
    ('founded','opened','kuruluş','açılış'),
)
MEASURE_PAIRS = (
    ('height_m','width_m','yükseklik','genişlik'),
    ('length_m','width_m','uzunluk','genişlik'),
)


def derive(claims, conflicts=()):
    fields={c['property']:c for c in claims if c['property'] not in conflicts}
    out=[]
    for kind,pairs in (('calendar_year_gap',YEAR_PAIRS),('reported_length_difference_m',MEASURE_PAIRS)):
        # At most one conclusion of each kind, prioritizing the most
        # relevant pair. Never compare areas with lengths or different subjects.
        for a,b,_,_ in pairs:
            if a not in fields or b not in fields:
                continue
            x,y=fields[a],fields[b]
            if any(type(c['value']) is not int or c['value']<=0 for c in (x,y)):
                continue
            out.append(dict(kind=kind,premises=[a,b],difference=abs(x['value']-y['value']),
                ordering='same' if x['value']==y['value'] else 'first_greater' if x['value']>y['value'] else 'second_greater',
                source_ids=sorted(set(x['source_ids']+y['source_ids'])),
                verification='derived_from_corroborated_premises' if all(c['verification']==AGREEMENT for c in (x,y)) else 'conditional_on_reported_premises'))
            break
    return out


def render(item):
    pairs=YEAR_PAIRS if item['kind']=='calendar_year_gap' else MEASURE_PAIRS
    a,b=next((a,b) for x,y,a,b in pairs if [x,y]==item['premises'])
    difference=item['difference']
    prefix=('Kaynaklarda bildirilen değerler doğruysa, ' if item['verification']=='conditional_on_reported_premises'
            else 'Bu değerleri karşılaştırınca, ')
    if item['kind']=='calendar_year_gap':
        if item['ordering']=='same':
            line=a+' ve '+b+' aynı takvim yılına denk geliyor. Bu, aynı tarihte gerçekleştiği anlamına gelmez.'
        else:
            early,late=(a,b) if item['ordering']=='second_greater' else (b,a)
            line=early+' yılı, '+late+' yılından '+str(difference)+' yıl önce. Bu fark tam geçen süreyi göstermez.'
    elif item['ordering']=='same':
        line='bildirilen '+a+' ve '+b+' değerleri eşit.'
    else:
        longer,shorter=(a,b) if item['ordering']=='first_greater' else (b,a)
        line='bildirilen '+longer+' değeri, '+shorter+' değerinden '+format(difference,',').replace(',','.')+' metre daha büyük.'
    return prefix+line+' ['+', '.join(map(str,item['source_ids']))+']'
