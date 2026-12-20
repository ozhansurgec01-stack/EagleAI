"""Grounded presentation of validated public counts; never a source vote.

Only accepted, corroborated records are summarized. No raw source passage
or assistant answer is replayed. Evidence forms are captured by the extractor.
"""
from collections import defaultdict
from .dialogue import LABELS

SUBJECT={
    'mars':"Mars'ın",'mercury':"Merkür'ün",'venus':"Venüs'ün",'earth':"Dünya'nın",
    'solar system':'Güneş Sistemi’nde','insect':'Tipik bir yetişkin böceğin',
    'spider':'Tipik bir örümceğin','adult human':'Tipik bir yetişkin insanın',
    'octopus':'Tipik bir ahtapotun',
}
POSSESSIVE={'moon':'doğal uydusu','planet':'gezegen','leg':'bacağı',
            'side':'kenarı','bone':'kemiği','tooth':'dişi','arm':'kolu'}
NOUN={'moon':'doğal uydu','planet':'gezegen','leg':'bacak',
      'side':'kenar','bone':'kemik','tooth':'diş','arm':'kol'}

def statement(entity,prop,value):
    subject=SUBJECT.get(entity,LABELS[entity]+'in')
    noun=POSSESSIVE[prop]
    if value==0:return f'{subject} hiç {noun} yok (sayı: 0).'
    return f'{subject} {value} {noun} var.'

def _accepted(z,sources):
    allowed={(r['url'],r['title']) for r in sources}
    records=[];seen=set()
    for r in z.get('records',[]):
        key=(r.get('url'),r.get('publisher'))
        if key not in allowed or key in seen or r.get('reasons') or r.get('value')!=z.get('value'):continue
        seen.add(key);records.append(r)
    return records

def _shared_names(records,value):
    # A count agreement does not itself corroborate the listed names.
    groups=defaultdict(set);display={}
    for r in records:
        form=r.get('evidence_form',{})
        if form.get('kind')!='enumeration':continue
        names=form.get('names') or []
        if len(names)!=value:continue
        key=tuple(sorted(n.casefold() for n in names))
        groups[key].add(r['publisher']);display.setdefault(key,names)
    verified=[k for k,v in groups.items() if len(v)>=2]
    # A conflicting enumeration is not presented as a verified name list.
    return display[verified[0]] if len(verified)==1 and len(groups)==1 else []

def _source_sentence(row,prop,value):
    publisher=row['publisher'];noun=NOUN[prop]
    form=row.get('evidence_form') or {}
    kind=form.get('kind')
    if kind=='pairs':
        pairs=form['pairs']
        return f'{publisher}, {pairs} çift {noun} olduğunu belirtiyor. Her çift iki tane olduğundan {pairs} × 2 = {value}.'
    if kind=='definition':
        return f'{publisher}, şekli {value} kenarlı bir çokgen olarak tanımlıyor.'
    if kind=='explicit_absence':
        return f'{publisher}, bu özelliğin bulunmadığını açıkça belirtiyor; sayı 0.'
    if kind=='enumeration':
        return f'{publisher}, {value} {noun} sayıyor ve adlarını sıralıyor.'
    if kind=='unique_satellite':
        return f'{publisher}, tek doğal uydu olduğunu açıkça belirtiyor.'
    return f'{publisher}, {noun} sayısını doğrudan {value} olarak veriyor.'

def present(p,z,answer,style):
    """Keep original provenance, date and verification status unchanged."""
    if not answer.get('ok'):return answer
    rows=_accepted(z,answer.get('research_sources',[]))
    if len({r['publisher'] for r in rows})<2:return answer
    value=z['value'];entity=p['entity'];prop=p['property']
    line=statement(entity,prop,value)
    names=_shared_names(rows,value)
    publishers=list(dict.fromkeys(r['publisher'] for r in rows))
    if names and style!='brief':
        line+=' İki yayıncıda aynı adlar yer alıyor: '+', '.join(names[:-1])+(' ve ' if len(names)>1 else '')+names[-1]+'.'
    if style=='explain':
        # One representative per accepted publisher, preferring a richer
        # evidence form over an otherwise identical numeric statement.
        chosen={}
        for r in rows:
            old=chosen.get(r['publisher'])
            if old is None or (old.get('evidence_form',{}).get('kind')=='exact_count' and r.get('evidence_form',{}).get('kind')!='exact_count'):
                chosen[r['publisher']]=r
        line+='\n'+ '\n'.join('• '+_source_sentence(r,prop,value) for r in chosen.values())
        line+='\nKapsam ve sayı uyuştuğu için bu sonucu destekliyorlar.'
        if any(r.get('evidence_form',{}).get('kind')=='enumeration' for r in rows) and not names:
            line+=' Sayıya ilişkin uyum, adların da doğrulandığı anlamına gelmez.'
    elif style=='simple':
        pair=next((r.get('evidence_form') for r in rows if r.get('evidence_form',{}).get('kind')=='pairs'),None)
        if pair:line+=f" Yani {pair['pairs']} çift {NOUN[prop]} × 2 = {value} {NOUN[prop]}."
        elif value==0:line+=' Kaynaklar bu özelliğin olmadığını destekliyor.'
        else:line+=' Kaynaklarda bu sayı aynı kapsamda veriliyor.'
    # Never claim an origin or biological reason from count-only evidence.
    line+='\nKaynaklar: '+', '.join(publishers)+'.'
    dates=sorted({r['retrieved_at'] for r in rows if r.get('retrieved_at')})
    if dates:line+=' Kayıt tarihi: '+(dates[0] if len(dates)==1 else dates[0]+' – '+dates[-1])+'.'
    if not answer.get('web_search'):line+=' Yeni web araştırması yapılmadı.'
    else:line+=' Bu bilgi yeni kaynak araştırmasından doğrulandı.'
    answer['answer']=line
    answer.update(presentation_version='lesson42',presentation_style=style)
    return answer
