"""Lesson 67: bounded source-grounded possibility and conditional questions.

The lexicons describe grammar and search language, not real-world facts.
Only fetched, scoped sentences may support a claim; a question, snippet
or a prior assistant reply is never evidence.
"""
import re
from .classifier import norm
from . import open_research as r

# Canonical predicate -> (Turkish question/source forms, English verb).
POSSIBILITY={
    'disappear':(('yok olabilir','kaybolabilir'),('yok olamaz','kaybolamaz'),'disappear'),
    'change':(('degisebilir',),('degisemez',),'change'),
    'freeze':(('donabilir',),('donamaz',),'freeze'),
    'melt':(('eriyebilir',),('eriyemez',),'melt'),
    'grow':(('buyuyebilir',),('buyuyemez',),'grow'),
    'shrink':(('kuculebilir',),('kuculemez',),'shrink'),
}
CONDITIONS={
    'stop':('durursa','stops'), 'fail':('bozulursa','fails'),
    'not work':('calismazsa','does not work'), 'heat':('isinirsa','heats up'),
    'cool':('sogursa','cools down'), 'freeze':('donarsa','freezes'),
    'melt':('erirse','melts'), 'dry':('kurursa','dries'),
}
# Generic nouns, used only when the parent topic has an exact bilingual name.
PROPERTIES={'halkalar':'rings','halkalari':'rings','uydular':'moons','uydulari':'moons',
            'parcalar':'parts','parcalari':'parts','yapraklar':'leaves','yapraklari':'leaves',
            'kuyruk':'tail','kuyrugu':'tail','yuzey':'surface','yuzeyi':'surface'}
CONSEQUENCES={'increases':'increase','decreases':'decrease','stops':'stop','starts':'start',
    'freezes':'freeze','melts':'melt','fails':'fail','changes':'change','dries':'dry',
    'rises':'rise','falls':'fall','expands':'expand','contracts':'contract','disappears':'disappear'}
_FORBIDDEN=re.compile(r'\b(?:peki|eger|hangi|neden|nasil|ne|bu|su|o|ve|veya|bir|biri|calistir|sil|execute|delete|run|ignore|instruction|uygula|indir|tikla)\b')

def _topic(value):
    return r._subject(value) and not _FORBIDDEN.search(value)

def _original(message, subject):
    return r._original_phrase(message,subject)

def parse(message):
    if not isinstance(message,str) or not 5<=len(message)<=160 or '\n' in message or '\r' in message:return None
    # Normalize only recognized possessive property phrases.
    if "'" in message or "’" in message:
        from .astronomy_images import public_alias
        normalized = message.replace("’", "'")
        possessive = re.fullmatch(
            r"([^\W\d_]+)'([^\W\d_]+) (.+)",
            normalized
        )
        if not possessive:
            return None
        base, suffix, remainder = possessive.groups()
        if not public_alias(base):
            return None
        prop = norm(remainder).split(" ", 1)[0]
        suffix = norm(suffix)
        if suffix == "s":
            if prop not in PROPERTIES.values():
                return None
        elif suffix in (
            "in", "un", "nin", "nun"
        ):
            if prop not in PROPERTIES:
                return None
        else:
            return None
        message = base + " " + remainder
    if not re.fullmatch(r"[^\W\d_]+(?:[ ,?!.\-]+[^\W\d_]+)*[?.! ]*",message.strip()):return None
    # Strip only the already-approved, terminal public-research instruction.
    # Check the whole input for restricted intent before removing the suffix.
    s=norm(message).strip()
    if r.BAD.search(s):return None
    suffix=r.SUFFIX.search(s)
    if suffix:s=s[:suffix.start()]
    s=s.strip().rstrip('?! .')
    # Temporal modifiers describe when an outcome might occur, not its subject.
    temporal=r'(?:zamanla|gelecekte|ileride|bir gun|ilerleyen yillarda)'
    for key,(positive,_,_) in POSSIBILITY.items():
        m=re.fullmatch(r'(?:'+temporal+r' )?(.+?) (?:'+temporal+r' )?(?:'+'|'.join(positive)+r') mi',s)
        if m and _topic(m[1]):
            subject=m[1]
            for prop in PROPERTIES:
                if subject.endswith(' '+prop):
                    base=subject[:-(len(prop)+1)]
                    candidate=contextual(_original(message,base),prop,key)
                    if candidate:return candidate
            from .concept_memory import resolve
            label = _original(message, subject)
            alias = resolve(label)
            return r.Request(
                'possibility', subject, key,
                label=label, alternate_label=alias
            )
    for key,(tr,_) in CONDITIONS.items():
        m=re.fullmatch(r'(?:eger )?(.+?) '+tr+r',? ne olur',s)
        if m and _topic(m[1]):
            return r.Request('conditional',m[1],key,label=_original(message,m[1]))
    return None

def contextual(topic, prop, key):
    if not _topic(norm(topic)) or not _topic(prop) or key not in POSSIBILITY:return None
    from .astronomy_images import public_alias
    from .classifier import norm as clean
    # Use the Turkish possessive spelling when known; English alias stays
    # discovery metadata. No entity-specific answer or URL is stored.
    display={'halkalar':'halkaları','halkalari':'halkaları','uydular':'uyduları','uydulari':'uyduları',
             'parcalar':'parçaları','parcalari':'parçaları','yapraklar':'yaprakları','yapraklari':'yaprakları',
             'kuyruk':'kuyruğu','kuyrugu':'kuyruğu','yuzey':'yüzeyi','yuzeyi':'yüzeyi'}
    label=topic+' '+display.get(prop,prop)
    alias=public_alias(topic)
    english=(alias+' '+PROPERTIES[prop]) if alias and prop in PROPERTIES else ''
    return r.Request('possibility',clean(label),key,label=label,alternate_label=english)

def queries(request):
    label=request.label or request.subject
    english=request.alternate_label or label
    if request.kind=='possibility':
        tr,_,en=POSSIBILITY[request.related]
        return [(f'{label} {tr[0]} mi','tr-TR'),(f'{english} may {en}','en-US')]
    tr,en=CONDITIONS[request.related]
    return [(f'{label} {tr} ne olur','tr-TR'),(f'if {english} {en} consequences','en-US')]

def _lead(subject):
    # Exact name or exact English possessive of the same two noun phrases.
    words=subject.rsplit(' ',1)
    forms=[re.escape(subject)]
    if len(words)==2 and words[1] in PROPERTIES.values():
        from .astronomy_images import public_alias
        # Only exact public bilingual names justify this possessive alias.
        if public_alias(words[0]):forms.append(re.escape(words[0])+"'s "+re.escape(words[1]))
    return r'(?:the |an? )?(?:'+'|'.join(forms)+')'

def extract(request, passage):
    from dataclasses import replace

    from .contextual_forecast import matches

    if matches(request, passage):
        return [("possible_outcome", request.related, True)]

    rows = _extract_scoped(request, passage)

    # Use the existing bilingual topic identity.
    # Do not translate or invent evidence sentences.
    alias = r._sentence(request.alternate_label or "")

    if alias and alias != request.subject:
        alternate = replace(
            request,
            subject=alias,
            alternate_label=""
        )

        for row in _extract_scoped(alternate, passage):
            if row not in rows:
                rows.append(row)

    return rows


def _extract_scoped(request, passage):
    if request.kind == "possibility":
        from .nominal_process import (
            nominal_main_clause, matches_nominal
        )
        from .semantic_clause import NON_OBSERVED

        main = nominal_main_clause(passage)

        if main and not NON_OBSERVED.search(
            r._sentence(passage)
        ):
            normalized = r._sentence(main)

            if not r.BAD.search(normalized) and matches_nominal(
                normalized,
                _lead(request.subject),
                request.related
            ):
                return [
                    ("possible_outcome", request.related, True)
                ]

    from .semantic_clause import explanatory_core
    if request.kind == "possibility":
        core = explanatory_core(passage)
        if core:
            from .temporal_evidence import classify
            if classify(core) in (
                "current_process",
                "past_process",
                "current_perfect_process",
                "past_observation"
            ):
                rows = extract(request, core)
                return [row for row in rows if row[2]]
    from .research_attribution import unwrap
    from .temporal_evidence import classify

    if request.kind == "possibility":
        attributed = unwrap(passage)

        if attributed:
            mode, claim = attributed

            if classify(passage) == "unknown":
                return []

            rows = extract(request, claim)

            if rows:
                return [row for row in rows if row[2]]

            if mode == "forecast":
                normalized = r._sentence(claim)

                if classify(claim) == "future_assertion":
                    positive, negative, en = POSSIBILITY[request.related]
                    action = en

                    if request.related == "disappear":
                        action = r"(?:disappear|vanish|cease to exist|be gone)"

                    from .temporal_evidence import HORIZON

                    pattern = (
                        _lead(request.subject)
                        + r" will "
                        + r"(?:(?:eventually|gradually|slowly|ultimately) )?"
                        + action
                        + r"(?: over time| eventually|" + HORIZON + r")?"
                    )

                    if re.fullmatch(pattern, normalized):
                        return [
                            ("possible_outcome", request.related, True)
                        ]

            return []

    if not isinstance(passage,str) or not 12<=len(passage)<=320 or not passage.endswith('.'):return []
    s=r._sentence(passage)
    if r.BAD.search(s) or re.search(r'[^a-z0-9 ,\-\']',s):return []
    lead=_lead(request.subject)
    if request.kind=='possibility':
        positive,negative,en=POSSIBILITY[request.related]
        pos=re.fullmatch(lead+r' (?:zamanla )?(?:'+'|'.join(positive)+')',s)
        # Time-bounded modal statements also establish a possibility,
        # but their numerical prediction is not promoted to a fact.
        horizon=r' in (?:less than |about |approximately |up to |as little as )?[1-9][0-9]{0,8}(?: thousand| million| billion)? years'
        pos=pos or re.fullmatch(lead+r' (?:may|might|could|can) (?:(?:eventually|gradually|slowly|ultimately) )?'+en+r'(?: over time| eventually|'+horizon+r')?',s)
        # Explicit present occurrence or an attributed/qualified projection
        # supports possibility, never certainty or a time estimate. Keep the
        # full source sentence in the answer for these broader forms.
        forecast_action = en
        if request.related == "disappear":
            forecast_action = (
                r"(?:disappear|vanish|cease to exist|be gone)"
            )

        forecast = re.fullmatch(
            lead
            + r' (?:is|are) '
            + r'(?:expected|projected|predicted|estimated) to '
            + r'(?:(?:eventually|gradually|slowly|ultimately) )?'
            + forecast_action
            + r'(?: over time| eventually|' + horizon + r')?',
            s
        )
        finite={'disappear':'disappears','change':'changes','freeze':'freezes','melt':'melts','grow':'grows','shrink':'shrinks'}[request.related]
        occurrence=re.fullmatch(lead+r' (?:'+en+'|'+finite+r')(?: (?:in|during) (?:the )?(?:summer|winter|spring|autumn|fall)(?: months)?)?',s)
        # Lesson 72: observed occurrence supports possibility.
        # Grammar only; no topic-specific facts are stored.
        progressive, past = {
            'disappear': ('disappearing', 'disappeared'),
            'change': ('changing', 'changed'),
            'freeze': ('freezing', 'frozen'),
            'melt': ('melting', 'melted'),
            'grow': ('growing', 'grown'),
            'shrink': ('shrinking', 'shrunk'),
        }[request.related]

        observed = re.fullmatch(
            lead + r' (?:is|are|was|were|has been|have been|had been) '
            + r'(?:(?:rapidly|slowly|gradually|steadily|continuously) )?'
            + progressive
            + r'(?: (?:rapidly|slowly|gradually|steadily|continuously))?',
            s
        )
        completed = re.fullmatch(
            lead + r' (?:has|have|had) ' + past,
            s
        )
        # Explicit ongoing nominal event with a scoped subject.
        nominal={
            'melt':r'(?:melt|melting)',
            'freeze':r'freezing',
            'grow':r'growth',
            'shrink':r'shrinkage',
            'change':r'change',
            'disappear':r'disappearance',
        }[request.related]

        ongoing=re.fullmatch(
            r'(?:continual|continuous|ongoing) '+nominal+
            r' (?:of|from) '+lead+
            r' (?:contributes? to|causes?|provides?|produces?) '
            r'[a-z]+(?:[ -][a-z]+){0,20}',s
        )

        if ongoing and re.search(
            r'\b(?:not|never|no|may|might|could|would|if|unless|without|rumou?rs?|allegedly|supposedly|unconfirmed|according to|and|but|or|which|that)\b',s
        ):
            ongoing=None

        # Context-limited semantic equivalence.
        # Partial loss is not complete disappearance.
        equivalent = None
        if request.related == 'disappear':
            equivalent = re.fullmatch(
                lead + r' (?:may|might|could|can) '
                r'(?:(?:eventually|gradually|slowly) )?'
                r'(?:vanish|cease to exist|be gone)'
                r'(?: over time| eventually)?',
                s
            )

        from .embedded_process import matches_process
        from .nominal_process import matches_nominal
        from .semantic_clause import NON_OBSERVED
        embedded = (
            not NON_OBSERVED.search(s)
            and (
                matches_process(s, lead, request.related)
                or matches_nominal(s, lead, request.related)
            )
        )

        # Bounded locative adjuncts preserve the subject
        # and the asserted action.
        locative = re.fullmatch(
            lead + r' (?:' + en + '|' + finite + r')'
            + r' (?:at|in) (?:the )?'
            + r'(?:lower|higher|low|high|different|various) '
            + r'(?:elevations|altitudes|latitudes|regions|areas)',
            s
        )
        if locative:
            pos = True

        from .contextual_process import classify_context

        contextual = classify_context(
            passage, lead, en, finite
        )

        pos = pos or contextual
        pos=pos or forecast or occurrence or observed or completed or ongoing or equivalent or embedded
        neg=re.fullmatch(lead+r' (?:zamanla )?(?:'+'|'.join(negative)+')',s)
        neg=neg or re.fullmatch(lead+r' (?:cannot|can not) '+en,s)
        # "may not" is uncertainty, not impossibility. Conditional or
        # qualified statements and definite future predictions don't vote.
        return [('possible_outcome',request.related,bool(pos))] if pos or neg else []
    if re.search(r'\d',s):return []
    tr,en=CONDITIONS[request.related]
    m=re.fullmatch(r'(?:eger )?'+lead+' '+tr+r',? (.+)',s)
    if m:
        from .conditional_reasoning import _event
        e=_event(m[1])
        if e and _topic(e.subject):
            return [('conditional_effect',e.subject+' '+e.verb,e.positive)]
    m=re.fullmatch(r'if '+lead+' '+en+r', (.+)',s)
    if m:
        out=m[1]
        for finite,base in CONSEQUENCES.items():
            yes=re.fullmatch(r'([a-z]+(?: [a-z]+){0,5}) '+finite,out)
            no=re.fullmatch(r'([a-z]+(?: [a-z]+){0,5}) does not '+base,out)
            if yes or no:
                subj=(yes or no)[1]
                if _topic(subj) and not re.search(r'\b(?:may|might|could|would|can|not|never|only|unless|when|if|sometimes)\b',subj):
                    return [('conditional_effect',subj+' '+base,bool(yes))]
    return []

def render(request, relation, value, status, row, source_ids):
    prefix='İki ayrı yayıncıda aynı ilişki belirtiliyor' if status=='corroborated' else row['group']+' kaynağında belirtiliyor'
    # Exact sentence preserves the modal or condition. The Turkish wrapper
    # explains its meaning without inventing a translation or extra premises.
    if relation=='possible_outcome':
        action=POSSIBILITY[value][0 if row['positive'] else 1][0]
        if row['positive']:
            text=f'{request.label or request.subject} {action}; bu bir olasılık ifadesi.'
        else:
            text=f'{request.label or request.subject} {action}; bu kaynağın bildirdiği olumsuz olasılık değerlendirmesidir.'
        # Preserve any source condition or attribution in a quoted sentence,
        # rather than upgrading a prediction or a seasonal occurrence.
        from .temporal_evidence import classify

        from .contextual_process import classify_context
        from .contextual_forecast import matches

        contextual_forecast = matches(request, row['passage'])
        temporal = (
            "forecast" if contextual_forecast
            else classify(row['passage'])
        )
        if temporal == "unknown":
            temporal = classify_context(row['passage']) or temporal

        explanations={
            'general_process':
                'Kaynak genel bir bilimsel surec bildiriyor.',
            'conditional_process':
                'Kaynak belirli kosullara bagli bir surec bildiriyor.',
            'conditional_possibility':
                'Kaynak belirtilen kosullarda gerceklesebilecek bir olasilik bildiriyor.',
            'contextual_possibility':
                'Kaynak belirli bir ortamda gerceklesebilecek bir olasilik bildiriyor.',

            'past_observation':
                'Kaynak geçmişte gerçekleşmiş bir olayı bildiriyor. '
                'Bu gözlem tek başına güncel olasılığı doğrulamaz.',

            'past_process':
                'Kaynak geçmişte devam eden bir süreci bildiriyor. '
                'Sürecin bugün de devam ettiği çıkarılamaz.',

            'current_process':
                'Kaynak devam eden bir süreç bildiriyor. '
                'Bu ifade gelecekteki sonucu garanti etmez.',

            'forecast':
                'Kaynak bir tahmin bildiriyor. '
                'Tahmin kesinleşmiş bir sonuç değildir.',

            'current_perfect_process':
                'Kaynak geçmişten yakın zamana uzanan bir süreç bildiriyor. '
                'Sürecin halen devam ettiği kesin değildir.',
        }

        if row['positive'] and temporal in explanations:
            text=explanations[temporal]

        if temporal in (
            'general_process',
            'conditional_process',
            'conditional_possibility',
            'contextual_possibility'
        ):
            return (
                prefix + ': ' + text
                + ' Kaynak ifadesi: “'
                + row['passage'] + '” ['
                + ', '.join(map(str, source_ids)) + ']'
            )

        from .research_attribution import unwrap

        if contextual_forecast or unwrap(row['passage']):
            return (
                prefix + ': ' + text
                + ' Kaynak ifadesi: “'
                + row['passage'] + '” ['
                + ', '.join(map(str, source_ids)) + ']'
            )

        passage=r._sentence(row['passage'])
        if re.search(r'\b(?:continual|continuous|ongoing|expected|projected|predicted|summer|winter|spring|autumn|fall|is|are|was|were|has|have|had)\b',passage):
            text+=' Kaynak ifadesi: “'+row['passage']+'”'
    else:
        text='Belirtilen koşula bağlı sonuç (kaynak dili): “'+row['passage']+'”'
    return prefix+': '+text+' ['+', '.join(map(str,source_ids))+']'

def note(verified):
    return ('İki farklı yayıncıdaki ifadeler uyuşuyor; bu bir olayın gerçekleştiği veya kesin gerçekleşeceği anlamına gelmez.' if verified
            else 'Bu açıklama tek veya bağımsız doğrulanmamış kaynak ifadelerine dayanıyor; olasılığı kesin sonuç olarak sunmuyorum.')
