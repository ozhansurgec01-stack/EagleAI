"""Lesson 75: conservative temporal grammar classification."""

import re
import unicodedata

BASE=r"(?:melt|freeze|grow|shrink|change|disappear)"
PAST=r"(?:melted|frozen|grown|shrunk|changed|disappeared)"
PROG=r"(?:melting|freezing|growing|shrinking|changing|disappearing)"

RATE=r"(?:rapidly|slowly|gradually|steadily|continuously)"
PROG=r"(?:"+RATE+r" )?"+PROG+r"(?: "+RATE+r")?"
SUBJECT=r"(?:[a-zçğıöşü]+(?:'s)?(?: [a-zçğıöşü]+(?:'s)?){0,5})"

UNSAFE=re.compile(
    r"\b(?:if|unless|and|but|or|that|which|"
    r"rumou?rs?|allegedly|supposedly|unconfirmed|"
    r"reported|reports|says|said|claims|claimed|"
    r"according to|perhaps|possibly|never|"
    r"believe|believes|believed|think|thinks|thought|"
    r"whether|knows|know|nobody|maybe|apparently|"
    r"belki|sanırım|galiba|muhtemelen|diyor|"
    r"eğer|ama|fakat|ve|veya|iddia|söylenti)\b"
)

HORIZON=(
    r" in (?:less than |about |approximately |up to |as little as )?"
    r"[1-9][0-9]{0,8}(?: thousand| million| billion)? years"
)

MODAL_ACTION=(
    r"(?:(?:eventually|gradually|slowly|ultimately) )?"
    +r"(?:"+BASE+r"|vanish|cease to exist|be gone)"+
    r"(?: over time| eventually|"+HORIZON+r")?"
)

ENGLISH=(
    (r"will not "+BASE,
     "future_negative"),

    (r"(?:is|are) not (?:expected|projected|predicted|estimated) to "+BASE,
     "forecast_negative"),

    (r"(?:has|have) not been "+PROG,
     "current_perfect_negative"),

    (r"(?:has|have) been "+PROG,
     "current_perfect_process"),

    (r"(?:may|might|could) not "+MODAL_ACTION,
     "uncertain_negative"),

    (r"(?:cannot|can not) "+BASE,
     "negative_possibility"),

    (r"(?:is|are) (?:expected|projected|predicted|estimated) to "+MODAL_ACTION,
     "forecast"),

    (r"(?:may|might|could|can) "+MODAL_ACTION,
     "possibility"),

    (r"will not "+MODAL_ACTION,
     "future_negative"),
    (r"will "+MODAL_ACTION,
     "future_assertion"),

    (r"(?:has|have|had) not "+PAST,
     "past_negative"),

    (r"(?:has|have|had) "+PAST,
     "past_observation"),

    (r"(?:was|were) not "+PROG,
     "past_process_negative"),

    (r"(?:was|were) "+PROG,
     "past_process"),

    (r"(?:is|are) not "+PROG,
     "current_negative"),

    (r"(?:is|are) "+PROG,
     "current_process"),
)

# Verb morphology, not subject-specific facts.
TR_ROOT=r"(?:eri|don|büyü|küçül|değiş|kaybol)"

TURKISH=(
    (TR_ROOT+r"m[ae]y[ae]c[ae]k",
     "future_negative"),

    (TR_ROOT+r"m[ıiuü]yordu",
     "past_process_negative"),

    (TR_ROOT+r"[ıiuü]?yordu",
     "past_process"),

    (TR_ROOT+r"(?:y)?[ae]m[ae]z",
     "negative_possibility"),

    (TR_ROOT+r"m[ae](?:y)?[ae]bilir",
     "uncertain_negative"),

    (TR_ROOT+r"(?:y)?[ae]bilir",
     "possibility"),

    (TR_ROOT+r"m[ıiuü]yor",
     "current_negative"),

    (TR_ROOT+r"[ıiuü]?yor",
     "current_process"),

    (TR_ROOT+r"m[ae][dt][ıiuü]",
     "past_negative"),

    (TR_ROOT+r"[dt][ıiuü]",
     "past_observation"),

    (TR_ROOT+r"(?:y)?[ae]c[ae]k",
     "future_assertion"),
)

def classify(passage):
    from .semantic_clause import explanatory_core
    core = explanatory_core(passage)
    if core:
        scope = classify(core)
        if scope in (
            "current_process",
            "past_process",
            "current_perfect_process",
            "past_observation"
        ):
            return scope
        return "unknown"
    from .research_attribution import unwrap

    attributed = unwrap(passage)
    if attributed:
        mode, claim = attributed
        scope = classify(claim)

        if mode == "forecast":
            if scope in ("possibility", "forecast", "future_assertion"):
                return "forecast"
            return "unknown"

        if scope in (
            "possibility", "current_process",
            "current_perfect_process", "past_process",
            "past_observation", "forecast"
        ):
            return scope

        return "unknown"

    if not isinstance(passage,str):
        return "unknown"

    s=unicodedata.normalize("NFC",passage)
    s=s.replace("İ","i").replace(chr(8217),chr(39)).lower().strip()

    if not 4<=len(s)<=320 or not s.endswith("."):
        return "unknown"

    s=s[:-1]

    if UNSAFE.search(s):
        return "unknown"

    for pattern,status in ENGLISH+TURKISH:
        match=re.fullmatch("("+SUBJECT+") "+pattern,s)
        if match and not re.search(
            r"\b(?:not|no|can|cannot|could|may|might|will|"
            r"is|are|was|were|has|have|had|been)\b",
            match[1]
        ):
            return status

    return "unknown"
