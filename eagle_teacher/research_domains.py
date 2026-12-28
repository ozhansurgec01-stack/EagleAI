"""Domain-aware discovery, not factual evidence."""
import re
import unicodedata

DOMAINS = {
    "astronomy": (
        "planet", "gezegen", "saturn", "jupiter",
        "neptune", "uranus", "galaxy", "galaksi",
        "star", "yildiz", "asteroid", "telescope",
        "teleskop", "black hole", "kara delik",
        "exoplanet", "supernova", "astronomy"
    ),
    "climate": (
        "glacier", "glaciers", "buzul", "buzullar",
        "sea ice", "climate", "iklim", "warming",
        "sea level", "deniz buzu", "drought",
        "kuraklik", "permafrost", "atmosphere"
    ),
    "engineering": (
        "pump", "pumps", "pompa", "motor",
        "engine", "turbine", "turbin",
        "compressor", "kompresor", "refrigerator",
        "buzdolabi", "generator", "jenerator",
        "hydraulic", "hidrolik", "transformer",
        "bearing", "gearbox", "valve", "robot"
    ),
    "biology": (
        "coral", "mercan", "photosynthesis",
        "fotosentez", "bacteria", "bakteri",
        "cell", "hucre", "dna", "genetics",
        "ecosystem", "ekosistem", "evolution",
        "evrim", "protein", "enzyme"
    ),
    "physics": (
        "gravity", "yercekimi", "quantum",
        "kuantum", "photon", "foton",
        "magnetic field", "manyetik alan",
        "relativity", "gorelilik", "neutron",
        "electron", "elektron", "particle"
    ),
    "economics": (
        "inflation", "enflasyon", "gdp",
        "gs yih", "gsyih", "unemployment",
        "issizlik", "economy", "ekonomi",
        "interest rate", "faiz", "recession"
    ),
    "health": (
        "disease", "hastalik", "diabetes",
        "diyabet", "vaccine", "asi", "cancer",
        "kanser", "infection", "enfeksiyon",
        "antibiotic", "antibiyotik"
    ),
}

# Extended scientific domain vocabulary.
DOMAINS["biology"] += (
    "plant", "plants", "bitki", "bitkiler",
    "botany", "botanik", "seed", "seeds",
    "tohum", "root", "roots", "leaf", "leaves",
    "yaprak", "germination", "cimlenme"
)

DOMAINS["climate"] += (
    "lake", "lakes", "gol", "goller",
    "river", "rivers", "nehir", "nehirler",
    "ocean", "oceans", "okyanus", "okyanuslar",
    "hydrology", "hidroloji", "snow", "kar"
)

DOMAINS["astronomy"] += (
    "stars", "yildizlar", "planets",
    "gezegenler", "planetary rings"
)

DOMAINS["engineering"] += (
    "klima", "klimalar", "air conditioner",
    "air conditioning", "hvac", "refrigeration",
    "sogutma", "heat pump", "evaporator",
    "condenser", "refrigerant", "sogutucu akiskan"
)

def normalize(text):
    text = text.lower().replace("ı", "i")
    text = unicodedata.normalize("NFKD", text)
    text = "".join(
        c for c in text
        if not unicodedata.combining(c)
    )
    return " ".join(re.findall(r"[a-z0-9]+", text))

def classify_domains(text):
    if not isinstance(text, str):
        return ()

    text = normalize(text)

    if not text or len(text) > 500:
        return ()

    scores = {}

    for domain, terms in DOMAINS.items():
        score = sum(
            bool(re.search(
                r"\b" + re.escape(term) + r"\b",
                text
            ))
            for term in terms
        )

        if score:
            scores[domain] = score

    return tuple(sorted(
        scores,
        key=lambda d: (-scores[d], d)
    ))
