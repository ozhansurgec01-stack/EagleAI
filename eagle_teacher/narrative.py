"""Lesson 62: deterministic Turkish prose over already checked claim units.

A sentence may share a citation only when every constituent has identical
source IDs and verification status. Only explicitly calculated research deductions are separated from source claims.
"""
from itertools import groupby
from . import detail_facts, derived_research

AGREEMENT = 'two_publisher_typed_agreement'
NUMERAL_NOUNS = dict(moons='uydusu', legs='bacağı', wheels='tekerleği',
                     strings='teli', keys='tuşu', floors='katı')
VERBS = dict(founded='kuruldu', opened='açıldı', signed='imzalandı',
             published='yayımlandı', released='piyasaya çıktı',
             completed='tamamlandı', discovered='keşfedildi',
             invented='icat edildi', built='inşa edildi')
MATERIALS = {'demir':'demirden', 'çelik':'çelikten', 'taş':'taştan', 'ahşap':'ahşaptan','cam':'camdan','beton':'betondan','tuğla':'tuğladan','bakır':'bakırdan','alüminyum':'alüminyumdan','plastik':'plastikten'}
NAMES = {'Sun':'Güneş', 'Earth':'Dünya', 'Moon':'Ay', 'Kuiper Belt':'Kuiper Kuşağı'}


def nominal(noun):
    vowels = [c for c in noun.lower() if c in 'aeıioöuü']
    harmony = dict(zip('aıeioöuü', 'ııiiuüuü'))
    return noun + ('t' if noun[-1:].lower() in 'fstkçşhp' else 'd') + harmony.get(vowels[-1] if vowels else 'i', 'i') + 'r'


def location(value):
    # Turkish spelling is a bounded approximation for foreign proper names.
    # Avoid inventing a city/country category from a location alone.
    vowels = [c for c in value.lower() if c in 'aeıioöuü']
    if not vowels or not value[-1:].isalpha():
        return 'bulunduğu yer ' + value
    # Common Turkish possessive place-name compounds take a linking n.
    if value.split()[-1] in ('Kuşağı','Denizi','Gölü','Adası','Okyanusu','Dağı','Vadisi','Körfezi'):
        return value + ("'nde" if vowels[-1] in 'eiöü' else "'nda") + ' bulunur'
    return value + "'" + ('t' if value[-1:].lower() in 'fstkçşhp' else 'd') + ('e' if vowels[-1] in 'eiöü' else 'a') + ' bulunur'


def _clauses(claims):
    values = {c['property']: NAMES.get(c['display'], c['display']) for c in claims}
    consumed = set()
    for c in claims:
        field = c['property']
        if field in consumed:
            continue
        value = str(values[field])
        if field == 'definition':
            material = MATERIALS.get(values.get('material'))
            if material:
                consumed.add('material')
            yield (material + ' yapılmış ' if material else '') + 'bir ' + nominal(value)
        elif field == 'location':
            yield location(value)
        elif field == 'material':
            material = MATERIALS.get(value)
            yield material + ' yapılmıştır' if material else 'yapı malzemesi ' + value
        elif field == 'discoverer':
            yield 'keşfeden kişi olarak ' + value + ' belirtiliyor'
        elif field == 'discovered' and 'discoverer' in values:
            consumed.add('discoverer')
            yield value + ' yılında ' + str(values['discoverer']) + ' tarafından keşfedildi'
        elif field in VERBS:
            yield value + ' yılında ' + VERBS[field]
        elif field in NUMERAL_NOUNS:
            yield value + ' ' + NUMERAL_NOUNS[field] + ' vardır'
        elif field in detail_facts.MEASURES:
            yield detail_facts.measurement_text(field, int(value))
        elif field in detail_facts.ROLES:
            yield value + ' tarafından ' + detail_facts.ROLES[field][2]
        elif field == 'orbit':
            yield value + ' çevresinde dolanır'
        elif field.startswith('purpose:'):
            yield value + ' için kullanılır'
        else:
            raise ValueError('Unknown narrative property')


def _sentence(topic, clauses):
    phrase = clauses[0] if len(clauses)==1 else ', '.join(clauses[:-1]) + ' ve ' + clauses[-1]
    if topic:
        return topic + ', ' + phrase + '.'
    # Turkish permits an implicit subject in the same evidence group.
    # Preserve proper-name capitalization and Turkish dotted i.
    return ('İ' if phrase.startswith('i') else phrase[0].upper()) + phrase[1:] + '.'


def compose(topic, claims, sources, conflicts, labels, *, focus=''):
    lookup = {s['id']: s['title'] for s in sources}
    lines = []
    key = lambda c: (c['verification'], tuple(c['source_ids']))
    for (status, ids), group in groupby(claims, key):
        clauses = list(_clauses(list(group)))
        # Short sentences, even when a publisher contributes five facts.
        for offset in range(0, len(clauses), 2):
            line = _sentence(topic if offset==0 else None, clauses[offset:offset+2])
            if offset == 0 and status != AGREEMENT:
                publisher = lookup[ids[0]]
                prefix = {"NASA":"NASA'ya göre ", "Türkçe Vikipedi":"Türkçe Vikipedi'ye göre "}.get(publisher, publisher+' kaynağına göre: ')
                line = prefix + line
            lines.append(line + ' [' + ', '.join(map(str, ids)) + ']')
    verified = all(c['verification'] == AGREEMENT for c in claims)
    partial = any(c['verification'] == AGREEMENT for c in claims)
    note = ('Bu bilgileri iki ayrı yayıncıdan karşılaştırdım.' if verified else
            'Bilgilerin bir bölümünü bağımsız olarak doğrulayamadım.' if partial else
            'Bu bilgileri kaynaklardan derledim, ancak bağımsız olarak doğrulayamadım.')
    if not focus and not any(c['property'] == 'definition' for c in claims):
        note += ' Temel türünü belirleyemedim.'
    if conflicts:
        note += ' Kaynakların çeliştiği şu bilgileri dahil etmedim: ' + ', '.join(labels[f] for f in conflicts) + '.'
    conclusions=derived_research.derive(claims,conflicts)
    if conclusions:
        lines.extend(derived_research.render(c) for c in conclusions)
    return ' '.join(lines) + '\n\n' + note
