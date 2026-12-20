"""Operator-maintained public topic catalogue, with no stored answer values.

Only exact reviewed aliases, semantic properties and publisher addresses live
here. New counts must be extracted and independently corroborated at runtime.
"""
from dataclasses import dataclass
import re

@dataclass(frozen=True)
class Topic:
    label: str
    aliases: tuple
    english: str
    prop: str
    subject: str
    urls: tuple
    family: str


def polygon(label,stem,english,possessive,urls):
    # No count is encoded in the grammar or returned from the catalogue.
    aliases=(stem,stem+possessive,'bir '+stem,'bir '+stem+possessive,
             stem+'ler',stem+'lerin',stem+'de')
    return Topic(label,aliases,english,'side',
                 rf'(?:a |an |every )?{re.escape(english)}(?:s)?',urls,'polygon')


GEOMETRY_CLASS='https://mathworld.wolfram.com/classroom/classes/Geometry.html'
SHAPE_TABLE='https://www.mathsisfun.com/shape.html'
TOPICS={
    'pentagon':polygon('Beşgen','besgen','pentagon','in',(
        'https://mathworld.wolfram.com/RegularPentagon.html',
        'https://www.mathsisfun.com/geometry/pentagon.html',GEOMETRY_CLASS,SHAPE_TABLE)),
    'heptagon':polygon('Yedigen','yedigen','heptagon','in',(
        'https://mathworld.wolfram.com/Heptagon.html',SHAPE_TABLE,GEOMETRY_CLASS)),
    'nonagon':polygon('Dokuzgen','dokuzgen','nonagon','in',(
        'https://mathworld.wolfram.com/Nonagon.html',SHAPE_TABLE,GEOMETRY_CLASS)),
    'decagon':polygon('Ongen','ongen','decagon','in',(GEOMETRY_CLASS,SHAPE_TABLE)),
    'octopus':Topic('Tipik ahtapot',('ahtapot','ahtapotun','ahtapotlar','ahtapotlarin','bir ahtapot','bir ahtapotun'),
        'octopus','arm',r'(?:an |the )?octopus|octopuses',(
        'https://ocean.si.edu/ocean-life/invertebrates/octopuses-squids-and-relatives',
        'https://www.amnh.org/explore/videos/kid-science/abcs-cephalopods-conservation-biologist-samantha-cheng',
        'https://www.montereybayaquarium.org/animals-the-ocean/animals-a-to-z/cephalopods',
        'https://www.fisheries.noaa.gov/science-blog/view-inside-kodiak-lab-aquarium-post-4'), 'animal'),
    'earth':Topic('Dünya',('dunya','dunyanin','dunyada'), 'Earth','moon',r'earth',(
        'https://science.nasa.gov/earth/facts/',
        'https://www.esa.int/media/earth-from-space-eyes-on-our-moon',
        'https://science.nasa.gov/image-article/apod-1999-april-19-the-full-moon/'), 'planet'),
}
# Stable English/Turkish property definitions; arm is deliberately not a leg or
# tentacle. Neither a foreign publisher nor user text can extend this registry.
ARM_ALIASES=('kol','kolu','kola','koldan','kollari')
ARM_NOUNS=('kol',)
PUBLISHER_ADDITIONS={'ocean.si.edu':'Smithsonian',
    'www.montereybayaquarium.org':'MontereyBayAquarium',
    'www.fisheries.noaa.gov':'NOAAFisheries','cd2-www.fisheries.noaa.gov':'NOAAFisheries'}
# Specialized publishers only vote on the explicitly reviewed subject/property.
PUBLISHER_SCOPE={'MontereyBayAquarium':frozenset({('octopus','arm')}),
                 'NOAAFisheries':frozenset({('octopus','arm')})}

def publisher_allowed(group,entity,prop):
    permitted=PUBLISHER_SCOPE.get(group)
    return bool(group) and (permitted is None or (entity,prop) in permitted)


def urls_for(entity,prop):
    topic=TOPICS.get(entity)
    return list(topic.urls) if topic and topic.prop==prop else []

def is_polygon(entity):
    return entity in ('triangle','hexagon','octagon') or (
        entity in TOPICS and TOPICS[entity].family=='polygon')

def new_count(entity,prop,text,num,words):
    """Handle exact scoped English forms not covered by the frozen verifier.
    Return a count only after a full match; never derive from the topic name.
    """
    topic=TOPICS.get(entity)
    if not topic or topic.prop!=prop:return None
    subject='(?:'+topic.subject+')'
    e=re.escape(topic.english.lower())
    if topic.family=='polygon':
        # A table row with the entity explicitly named, or an exact classroom
        # definition. No titles, unlabeled numbers, or arbitrary colon tails.
        forms=(
            e+r'\s*[-–]\s*'+num+r' sides',
            e+r': '+subject+r' (?:is|are) (?:a |an )?'+num+r'-sided polygons?',
            subject+r' (?:is|are) (?:a |an )?'+num+r'-sided polygons?(?: \(a flat shape with straight sides\))?',
            r'the regular '+e+r' is the regular polygon with '+num+r' sides(?:, as illustrated above)?',
            subject+r' (?:has|have) '+num+r' (?:straight )?sides',
        )
    elif entity=='octopus':
        # The two explicitly scoped taxonomy contrasts are not general
        # negation stripping; the other animal/property never votes here.
        forms=(
            subject+r' (?:has|have) '+num+r' arms',
            subject+r' (?:has|have) '+num+r' arms and (?:no|zero|0) tentacles',
            # Explicit generalization to the octopus taxon, not to an
            # individual named animal or another species.
            r'(?:[a-z]{1,30},? and all other|all) octopus species have '+num+r' arms and (?:no|zero|0) tentacles',
            subject+r' (?:has|have) '+num+r' arms, not tentacles like a lot of people think',
            subject+r' (?:has|have) '+num+r' arms while squid and cuttlefish have (?:\d{1,4}|'+ '|'.join(words)+r') arms plus (?:\d{1,4}|'+ '|'.join(words)+r') other specialized arms, called tentacles',
        )
    elif entity=='earth':
        # Explicit singular "only natural satellite" logically entails one.
        unique=(
            r"the moon is (?:earth['’]s only natural satellite|the only natural satellite of (?:the )?earth)",
            r"(?:in an unusual perspective for an earth-observing satellite, )?the copernicus sentinel-2 mission captures this image of earth['’]s only natural satellite",
        )
        if any(re.fullmatch(f,text) for f in unique):return 1
        forms=(
            subject+r' has '+num+r' (?:natural )?moons?',
            subject+r' has '+num+r' natural satellites?',
            subject+r' is the only planet in our solar system with only '+num+r' moon',
        )
    else:return None
    for f in forms:
        match=re.fullmatch(f,text)
        if match:
            w=match['n'];return int(w) if w.isdigit() else words[w]
    return None
