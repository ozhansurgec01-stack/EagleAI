"""Specialist publisher candidates."""

PUBLISHER_DOMAINS = {
    "astronomy": {
        "science.nasa.gov": "NASA",
        "www.jpl.nasa.gov": "NASA",
        "www.esa.int": "ESA",
        "www.eso.org": "ESO",
        "www.stsci.edu": "STScI",
        "aas.org": "American Astronomical Society",
        "www.iau.org": "International Astronomical Union",
    },
    "climate": {
        "www.ipcc.ch": "IPCC",
        "wmo.int": "WMO",
        "nsidc.org": "NSIDC",
        "climate.copernicus.eu": "Copernicus",
        "www.climate.gov": "NOAA",
        "www.usgs.gov": "USGS",
        "www.epa.gov": "US EPA",
    },
    "engineering": {
        "openstax.org": "OpenStax",
        "ocw.mit.edu": "MIT",
        "news.mit.edu": "MIT",
        "www.asme.org": "ASME",
        "eng.libretexts.org": "LibreTexts",
        "www.ieee.org": "IEEE",
        "www.energy.gov": "US Department of Energy",
        "www.nist.gov": "NIST",
        "www.iea.org": "International Energy Agency",
        "www.imeche.org": "IMechE",
        "www.ashrae.org": "ASHRAE",
        "www.energystar.gov": "ENERGY STAR",
        "nepis.epa.gov": "US EPA",
        "www.epa.gov": "US EPA",
        "www.nrel.gov": "NREL",
        "megep.meb.gov.tr": "MEB",
        "meslek.meb.gov.tr": "MEB",
        "engineering.purdue.edu": "Purdue University",
        "www.purdue.edu": "Purdue University",
        "archive.nptel.ac.in": "NPTEL",
        "qrg.northwestern.edu": "Northwestern University",
        "pressbooks.bccampus.ca": "BCcampus",
        "gyansanchay.csjmu.ac.in": "Chhatrapati Shahu Ji Maharaj University",
    },
    "physics": {
        "home.cern": "CERN",
        "www.aps.org": "APS",
        "physics.aps.org": "APS",
        "www.iop.org": "IOP",
        "openstax.org": "OpenStax",
        "www.nist.gov": "NIST",
        "phys.libretexts.org": "LibreTexts",
        "hyperphysics.phy-astr.gsu.edu": "Georgia State University",
    },
    "biology": {
        "openstax.org": "OpenStax",
        "www.nih.gov": "NIH",
        "www.ncbi.nlm.nih.gov": "NIH",
        "www.embl.org": "EMBL",
        "bio.libretexts.org": "LibreTexts",
        "www.noaa.gov": "NOAA",
        "www.nature.com": "Nature",
        "www.fisheries.noaa.gov": "NOAA",
        "www.kew.org": "Royal Botanic Gardens Kew",
    },
    "health": {
        "www.who.int": "WHO",
        "www.cdc.gov": "CDC",
        "www.nhs.uk": "NHS",
        "www.nih.gov": "NIH",
        "medlineplus.gov": "NIH",
        "www.fda.gov": "FDA",
        "www.ema.europa.eu": "EMA",
    },
    "economics": {
        "www.oecd.org": "OECD",
        "www.imf.org": "IMF",
        "www.worldbank.org": "World Bank",
        "data.worldbank.org": "World Bank",
        "www.tcmb.gov.tr": "TCMB",
        "data.tuik.gov.tr": "TUIK",
        "ec.europa.eu": "European Commission",
    },
    "general_science": {
        "www.science.org": "AAAS",
        "www.pnas.org": "PNAS",
        "royalsociety.org": "Royal Society",
        "www.nature.com": "Nature",
        "bilimvegelecek.com.tr": "Bilim ve Gelecek",
        "bilimgenc.tubitak.gov.tr": "TUBITAK",
        "www.tubitak.gov.tr": "TUBITAK",
    },
}

def publisher_candidates(topic, existing=None):
    from .research_domains import classify_domains

    existing = existing or {}
    domains = classify_domains(topic)

    hosts = {}
    groups = set()

    for domain in (*domains, "general_science"):
        for host, group in PUBLISHER_DOMAINS.get(
            domain, {}
        ).items():
            group = existing.get(host, group)

            if group in groups:
                continue

            hosts[host] = group
            groups.add(group)

    return hosts

def inventory():
    result = {}

    for publishers in PUBLISHER_DOMAINS.values():
        result.update(publishers)

    return result
