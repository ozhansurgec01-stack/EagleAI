"""Lesson 46: explain actual reconciliation decisions, never create votes.

The extractor and reconciliation engine remain the authority. A rejected
excerpt is not a claim; a duplicate can reveal a contradiction but not supply
an independent vote. Only validated publisher names, counts and capture dates
are displayed. Never copy rejected passages, URLs or instructions.
"""
from collections import defaultdict
from . import research
from .public_explanation import NOUN

REASONS={
    'unknown_publisher':'yayıncısı doğrulama listesinde olmayan',
    'outside_scope':'yayıncısının konu kapsamı uygun olmayan',
    'not_reviewed':'inceleme koşulunu karşılamayan',
    'stale_retrieval':'kayıt tarihi geçersiz veya güncellik sınırı dışında olan',
    'not_fresh_capture':'yeni araştırmada bugünkü kayıt olmayan',
    'no_exact_count':'sorulan özellik için açık ve kesin ifade içermeyen',
    'duplicate_excerpt':'tekrarlanan metin olduğu için ek kanıt sayılmayan',
}


def annotate(answer,p,z,*,previous_value=None,previous_date=None):
    """Add an evidence audit without changing verification or persistence."""
    if not z.get('records'):return answer
    rejected=defaultdict(set);accepted_keys=set()
    claims=defaultdict(lambda: {'publishers':set(),'independent_publishers':set(),'retrieved_at':set()})
    for index,row in enumerate(z['records']):
        reasons=set(row.get('reasons',[]))
        group=research.scoped_group(row.get('url'),p['entity'],p['property'])
        if 'unknown_publisher' in reasons and research.trusted_group(row.get('url')):
            reasons.remove('unknown_publisher');reasons.add('outside_scope')
        # Several search rounds may return identical records. Do not inflate
        # rejection counts; no raw keys leave this function.
        fields=(row.get('url'),row.get('retrieved_at'),row.get('value'))
        key=fields if all(type(x) in (str,int,type(None)) for x in fields) else ('malformed',index)
        for reason in reasons & REASONS.keys():rejected[reason].add(key)
        value=row.get('value')
        if group!=row.get('publisher') or not group or type(value) is not int or value<0 or reasons-{'duplicate_excerpt'}:
            continue
        item=claims[value]
        item['publishers'].add(group)
        item['retrieved_at'].add(row['retrieved_at'])
        if not reasons:
            item['independent_publishers'].add(group);accepted_keys.add(key)
    # Re-fetching the exact same accepted source in a retry is not a newly
    # excluded source. Different URLs may still contain redundant excerpts.
    if 'duplicate_excerpt' in rejected:
        rejected['duplicate_excerpt']-=accepted_keys
        if not rejected['duplicate_excerpt']:del rejected['duplicate_excerpt']
    conflict=z.get('conflict') is True and len(claims)>1
    changed=previous_value is not None and z.get('status')=='corroborated' and z.get('value')!=previous_value
    if not conflict and not changed and not rejected and answer.get('ok'):return answer
    audit={'version':'lesson46','status':'conflict' if conflict else 'changed_requires_review' if changed else 'filtered' if answer.get('ok') else 'insufficient',
           'entity':p['entity'],'property':p['property'],
           'excluded_records':{reason:len(keys) for reason,keys in sorted(rejected.items())},
           'eligible_publisher_count':len({g for item in claims.values() for g in item['independent_publishers']})}
    noun=NOUN[p['property']]
    additions=[]
    if conflict or changed:
        audit['claims']=[dict(value=v,**{k:sorted(values) for k,values in item.items()}) for v,item in sorted(claims.items())]
        descriptions=[f"{', '.join(item['publishers'])} {item['value']} {noun} bildiriyor (kayıt: {', '.join(item['retrieved_at'])})" for item in audit['claims']]
        shown=descriptions[:5]
        if len(descriptions)>5:shown.append(f'{len(descriptions)-5} farklı sayı daha')
        if changed:
            audit['previous_reviewed_value']=previous_value
            if previous_date:audit['previous_retrieved_at']=previous_date
            additions.append(f'Önceki incelenmiş kayıtta {previous_value} {noun} yer alıyordu'+(f' (kayıt: {previous_date})' if previous_date else '')+'. Yeni kayıtlara göre: '+'; '.join(shown)+'.')
            additions.append('Yeni kayıtlar kendi aralarında uyumlu olsa da eski kaydı kendiliğinden değiştirmiyorum.')
        else:
            additions.append('Aynı özellik için kaynakların bildirdiği farklı sayılar: '+'; '.join(shown)+'.')
            if z.get('conflicting_publishers'):
                additions.append(', '.join(z['conflicting_publishers'])+' kendi kayıtlarında da farklı sayılar bildiriyor.')
            additions.append('Daha fazla yayıncının aynı sayıyı vermesi tek başına çelişkiyi çözmez. Kapsam ve kayıtları yeniden incelemek gerekiyor.')
    elif not answer.get('ok') and claims:
        additions.append(f"Bu turda farklı metinlerle destek sağlayan uygun yayıncı sayısı: {audit['eligible_publisher_count']}. Kesin sonuç için en az iki farklı yayıncı gerekiyor.")
    if rejected:
        additions.append('Kanıt olarak dışarıda bırakılan kayıtlar: '+'; '.join(f'{len(rejected[reason])} {REASONS[reason]} kayıt' for reason in REASONS if reason in rejected)+'.')
        # Categories may overlap: the same capture can fail multiple checks.
        if len(rejected)>1:additions.append('Bir kayıt birden fazla koşulu karşılamamış olabilir.')
    if additions:
        answer['answer']+='\n'+' '.join(additions)
        if not answer.get('ok'):answer['error']=answer['answer']
    answer['teacher_evidence_audit']=audit
    return answer
