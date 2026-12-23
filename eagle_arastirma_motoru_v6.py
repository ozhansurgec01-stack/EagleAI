"""Eagle Research V6 - deterministic evidence processing."""

import re
from urllib.parse import urlsplit
from eagle_arastirma_v2 import kavram_norm
from eagle_arastirma_motoru_v5 import topic, sentences, matches as legacy_matches

def matches(n, names):
    if legacy_matches(n, names):
        return True
    return any(len(a) >= 4 and re.search(
        r"(?<!\w)" + re.escape(a) + r"(?:lar|ler)(?:i|in|e|a|de|da|den|dan|inin|inda|inde)?(?!\w)", n
    ) for a in names if a)

NOISE = re.compile(
    r"goz korkutucu|bu yazimizda|bu makalede|"
    r"tiklayin|sepete ekle|son dakika|"
    r"hakkinda bilgi al|tum haklari saklidir|"
    r"reklam|abone olun|"
    r"\b(?:com|net|org) tr\b"
)

DEPENDENT = re.compile(
    r"^(?:cunku|ancak|fakat|dolayisiyla|"
    r"bu sebeple|bunun sonucunda|bunun sebebi|bunun nedeni|bu nedenle|bu yuzden|"
    r"bu (?:enzimler|proteinler|molekuller|yapilar|maddeler|hucreler)\w*|bu durum|bu tanimlamaya gore|bu hizda|boylece|"
    r"sise acildiginda|bu tarihten sonra|bunun bir sonucu olarak|bu olay|"
    r"bu sayede|bu nedenle|bu sekilde)\b"
)

FUNCTION = re.compile(
    r"\b(?:temel gorev|temel islev|baslica gorev|"
    r"enerji uret|atp|sentez|islev|"
    r"gorevi|gorevleri|rolu|islevi)"
)

MECHANISM = re.compile(
    r"\b(?:mekanizma|surec|donus|"
    r"gercekles|olus|tepkime|reaksiyon)"
)

EXAMPLE = re.compile(
    r"\b(?:ornegin|mesela|ornek olarak)\b"
)

DEFINITION = re.compile(
    r"\b(?:\w+(?:dir|dur|tir|tur)|"
    r"denir|adlandirilir|tanimlanir)$"
)

def source_info(url):
    try:
        p = urlsplit(str(url or ""))
        if p.scheme not in ("http", "https"):
            return "", 0
        host = (p.hostname or "").lower()
        if not host:
            return "", 0
        if host.endswith(
            (".edu.tr", ".gov.tr", ".edu", ".gov")
        ):
            return host, 4
        if host == "tr.wikipedia.org":
            return host, 2
        # Explicit institutional publishers, not arbitrary .org domains.
        if any(host == d or host.endswith("." + d) for d in ("esa.int", "who.int", "cern.ch", "si.edu")):
            return host, 4
        return host, 1
    except ValueError:
        return "", 0


def quality(text):
    if not isinstance(text, str):
        return False

    text = text.strip()

    # Yarım kalmış kişi baş harfleri ve Roma rakamları.
    if re.search(r"\s(?:[A-ZÇĞİÖŞÜ]|[IVXLCDM]{2,})\.$", text):
        return False

    # Boş dil ve metadata alanları.
    if re.search(r":\s*[;)]", text):
        return False

    # Remove malformed metadata before sentence selection, not factual prose.
    n = kavram_norm(text)

    if not n or NOISE.search(n):
        return False

    # Karsilastirma evrensel iddialari tek kaynakla guvenli degildir.
    if re.search(r"\b(?:diger tum|diger butun|tum diger|butun diger)\b", n):
        return False

    if re.search(r"\b(?:saptadi|gozledi|ogrendiler|belirledi|tespit etti|gorevini tamamladi|veri aktarmayi surdurdu)$", n) and not re.match(r"^[A-ZÇĞİÖŞÜ][\w]+(?:\s+[A-ZÇĞİÖŞÜ][\w]+)+\s", text):
        return False

    # Detached observations and caption fragments are not standalone facts.
    if re.search(r"\b(?:bilgi topladi|olcumler? yapti|ipuclari elde etti|iletisim kesildi)$", n) and not re.match(r"^[A-ZÇĞİÖŞÜ][\w]+(?:\s+[A-ZÇĞİÖŞÜ][\w]+)+\s", text):
        return False
    if re.search(r"\b(?:ilk|son) (?:uzay araci|arastirma araci|uydu|sonda)$", n):
        return False

    if re.search(r"\b(?:bu|soz konusu) (?:arac|sonda|uydu|cihaz|deney|calisma|arastirma)\b", n):
        return False
    if re.search(r"\b(?:olcumleri? yapti|taradi|bilgi topladi|ipuclari elde etti)\b", n) and not re.match(r"^[A-ZÇĞİÖŞÜ][\w]+(?:\s+[A-ZÇĞİÖŞÜ][\w]+)+\s", text):
        return False

    if DEPENDENT.search(n):
        return False

    if re.search(r"https?://|www\.|\.com\b", text):
        return False

    # Tamamlanmamis cumleleri ele.
    if not text.endswith("."):
        return False

    if "\ufffd" in text or "..." in text or "…" in text:
        return False

    # Bozuk parantez ve koseli parantez yapisi.
    eslesmeler = {")": "(", "]": "["}
    yigin = []

    for karakter in text:
        if karakter in "([":
            yigin.append(karakter)
        elif karakter in ")]":
            if not yigin or yigin.pop() != eslesmeler[karakter]:
                return False

    if yigin:
        return False

    # Cumleye karismis SEO ve makale basliklari.
    if re.search(
        r"\bhakkinda\s+(?:genel\s+)?bilgi\s*[:;]",
        text.lower().replace("ı", "i")
    ):
        return False

    if re.search(
        r"\b(?:hakkinda bilgi|hakkinda her sey|"
        r"merak edilenler|bilmeniz gerekenler)\b",
        n
    ) and re.search(r"[:;]", text):
        return False

    # Eksik sembol ve bozuk liste aktarimi.
    if re.search(
        r"[:;,]\s*(?:veya|yahut|ya da)\s*[,;)\]]",
        text,
        re.I
    ):
        return False

    return True



def classify(text, names):
    n = kavram_norm(text)

    starts = any(
        n.startswith(a + " ")
        for a in names if a
    )

    alias_definition = any(re.search(r"\b(?:veya|ya da) (?:kisaca )?" + re.escape(a) + r"\b", n) for a in names if a)
    if alias_definition and DEFINITION.search(n):
        return "definition"

    if EXAMPLE.search(n):
        return "example"

    explicit_function = re.search(
        r"\b(?:temel gorev|temel islev|"
        r"baslica gorev|gorevi|gorevleri|"
        r"islevi|rolu)\b", n
    )

    property_end = re.search(
        r"\b(?:sahiptir|icerir|bulunur|"
        r"olusur|sahip)\b$", n
    )

    if starts and not property_end and re.search(
        r"\b(?:bir\s+(?:[a-z]+\s+){0,3}[a-z]+(?:dir|dur|tir|tur)|"
        r"(?:cuce gezegen|gezegen|organel|molekul|element|ulke|"
        r"yildiz|okyanus|hucre)(?:dir|dur|tir|tur))$", n
    ) and not re.search(r"\b(?:daha|en buyuk|en kucuk|yaklasik)\b", n):
        return "definition"

    if explicit_function or re.search(r"\batp\b.*\b(?:uretim\w*|sentez\w*|uretil\w*|uretir)\b", n):
        return "function"

    if FUNCTION.search(n) and re.search(r"\b(?:uretir|uretilir|ureten|sentezler|sentezlenir|saglar|donusturur)\b", n):
        return "function"

    if property_end:
        return "property"

    # Ozellik ve eylem bildiren cumleler.
    if re.search(
        r"\b(?:vardir|yoktur|bulunmaktadir|"
        r"sahiptir|icermektedir|"
        r"\w+mistir|\w+mustur|"
        r"\w+maktadir|\w+mektedir)\b$",
        n
    ):
        return "property"

    # Ilgi ekiyle baslayan ozellik ifadeleri.
    if any(
        re.match(
            r"^" + re.escape(a)
            + r"\s+(?:in|un|nin|nun)\s+",
            n
        )
        for a in names if a
    ):
        return "property"

    if starts and DEFINITION.search(n):
        # Quantified attributes are facts, not entity definitions.
        if re.search(r"\b\d+\b", n) and re.search(r"\b(?:yaklasik|derece\w*|kilometre\w*|yil\w*|gun\w*|yuzde|metre\w*)\b", n):
            return "property"
        return "definition"

    # Ansiklopedik biyografi tanimlari.
    if (
        starts
        and re.search(
            r"\(\s*\d{1,2}\s+\w+\s+\d{4}",
            text
        )
        and re.search(
            r"\b(?:fizikci|kimyager|matematikci|"
            r"bilim adami|bilim insani|"
            r"yazar|sair|sanatci|oyuncu|"
            r"muzisyen|filozof|muhendis|"
            r"politikaci|tarihci|akademisyen|"
            r"hekim|besteci|ressam|sporcu)$",
            n
        )
    ):
        return "definition"

    if FUNCTION.search(n):
        return "function"

    if MECHANISM.search(n):
        return "mechanism"

    return "property"


def similarity(a, b):
    x = set(kavram_norm(a).split())
    y = set(kavram_norm(b).split())
    return len(x & y) / max(1, len(x | y))




def redundant_fact(a, b):
    # A dated biography already contains its birth year. Do not repeat
    # a bare birth statement, but preserve new birthplace details.
    def birth_year(text):
        n = kavram_norm(text)
        m = re.search(r"\b(\d{4})\b", n)
        if m and (re.search(r"\b(?:dogdu|dogmustur|dunyaya gelmistir|dunyaya geldi)\b", n)
                  or re.search(r"\(\s*\d{1,2}\s+\w+\s+\d{4}", text)):
            return m.group(1)
        return None
    if all(re.search(r"\b(?:cok sayida|fazla sayi\w*)\b", kavram_norm(t)) and re.search(r"\bhucre\w*\b", kavram_norm(t)) for t in (a, b)):
        return True
    if birth_year(a) and birth_year(a) == birth_year(b):
        x, y = kavram_norm(a), kavram_norm(b)
        # Only suppress a birth statement if its location is already present.
        for short, long in ((x, y), (y, x)):
            m = re.search(r"\b\d{4}\s+(?:senesinde |yilinda )?(\w+)\s+(?:da|de)\s+(?:dunyaya gelmistir|dunyaya geldi|dogdu|dogmustur)$", short)
            if m and re.search(r"\b" + re.escape(m.group(1)) + r"\b", long):
                return True
    return False


def v6_sentences(text, names):
    text = re.sub(
        r'\[\d+\]', '', str(text or '')
    )[:24000]

    for c in re.split(
        r'(?<=[.!?])\s+|\n+', text
    ):
        c = ' '.join(c.split())
        c = re.sub(r'\s*\([^()]*;\s*sembolleri\s*:\s*(?:veya|yahut|ya da)\s*\)', '', c, flags=re.I)

        if not c:
            continue

        if len(c) >= 20:
            accepted = list(sentences(c))

            if accepted:
                yield from accepted
            else:
                yield ""

            continue

        if (
            c[0].isupper()
            and quality(c)
            and matches(kavram_norm(c), names)
            and classify(c, names) == "definition"
        ):
            yield c
        else:
            yield ""


def information_score(text):
    n = kavram_norm(text)
    score = 0

    patterns = (
        (5, r"\b(?:temel gorev\w*|temel islev\w*|"
            r"baslica gorev\w*|gorevi|islevi)\b"),

        (4, r"\b(?:uretir|ureten|sentezler|"
            r"donusturur|donusturen|saglar|"
            r"calisma prensibi)\b"),

        (3, r"\b(?:baskenti|nufusu|yuzolcumu|"
            r"resmi dili|para birimi|"
            r"kesfedildi|icat edildi)\b"),

        (2, r"\b(?:olusur|icerir|sahiptir|"
            r"gerceklesir|bulunur)\b"),

        (5, r"\b(?:atmosfer\w*|sicakli\w*|basinc\w*|kutle\w*|cap[ıi]?|yapisi|bilesim\w*|enerji|yuzey\w*|yorunge\w*|donus\w*)\b"),

        (-6, r"\b(?:adini almistir|adini .* almistir|"
             r"sembolu|sozcuklerinden|mitoloji\w*|tanrica\w*|"
             r"etimolojik)\b"),
    )

    for weight, pattern in patterns:
        if re.search(pattern, n):
            score += weight

    return score


def build_answer(question, rows):
    name = topic(question)
    names = {kavram_norm(name)} - {""}

    empty = {
        "ok": False,
        "answer": (
            "Bu konu için yeterli kaynak "
            "temelli açıklama çıkaramadım."
        ),
        "research_sources": [],
        "research_status": "insufficient"
    }

    if not names:
        return empty

    sources = []

    for row in rows or []:
        if not isinstance(row, dict):
            continue
        if row.get("content_loaded") is not True:
            continue

        url = str(row.get("url") or "")
        host, authority = source_info(url)

        if not host:
            continue

        aliases = {
            kavram_norm(a)
            for a in row.get("topic_aliases", [])
            if isinstance(a, str)
        } - {""}

        if host == "tr.wikipedia.org" and names & aliases:
            names.update(aliases)

        sources.append((row, url, host, authority))

    candidates = []

    for source_index, item in enumerate(sources):
        row, url, host, authority = item

        if not matches(
            kavram_norm(row.get("title", "")), names
        ):
            continue

        context_budget = 0

        for position, text in enumerate(
            v6_sentences(row.get("snippet"), names)
        ):
            if not quality(text):
                context_budget = 0
                continue

            normalized = kavram_norm(text)
            # Undated extracts cannot establish an ongoing state.
            # Keep historical facts, but omit claims of current activity.
            if re.search(r"\b(?:su anda|halen|halihazirda|bugun itibariyla)\b", normalized):
                context_budget = 0
                continue
            direct = matches(normalized, names)

            # In a general overview, a past-tense event mentioning the
            # topic only as a modifier is not a standalone topic fact.
            past_event = re.search(r"\b\w+(?:di|du|ti|tu)(?:lar|ler)?$", normalized)
            topic_subject = any(re.match(
                r"^" + re.escape(a) + r"(?:\s|$)", normalized
            ) and not re.match(
                r"^" + re.escape(a) + r"\s+(?:un|in|nun|nin|a|e|da|de|ta|te|u|i)\s", normalized
            ) for a in names)
            if past_event and not topic_subject and not re.search(
                r"\b(?:kesfedildi|icat edildi|kuruldu|dogdu|oldu)\b", normalized
            ):
                context_budget = 0
                continue

            # A temporal/locative statement about an unnamed entity is
            # not a standalone fact about the requested topic.
            if not topic_subject and re.match(
                r"^(?:su anda|halen|gunumuzde|o sirada|bu sirada)\s+",
                normalized
            ) and not any(re.match(
                r"^(?:su anda|halen|gunumuzde|o sirada|bu sirada)\s+"
                + re.escape(a) + r"\s+(?!cevresinde\b|yakininda\b|uzerinde\b|etrafında\b)",
                normalized
            ) for a in names):
                context_budget = 0
                continue

            if direct:
                category = classify(text, names)
                context_budget = (
                    3 if category == "definition" else 0
                )
            else:
                contextual = bool(
                    re.match(
                        r"^(?:kendi\s|"
                        r"(?:\w+\s){0,2}\w{3,}(?:i|u)\s)",
                        normalized
                    )
                    or (
                        re.match(
                            r"^\w{3,}(?:de|da|te|ta)\s",
                            normalized
                        )
                        and re.search(
                            r"\b(?:gerceklesir|olusur|"
                            r"meydana gelir|uretilir)\b$",
                            normalized
                        )
                    )
                )

                explicit_entity = bool(
                    re.search(
                        r"\b[A-ZÇĞİÖŞÜ][\w]+['’]",
                        text
                    )
                    or re.match(
                        r"^\w+\s+(?:gezegeni|yildizi|ulkesi|"
                        r"sehri|devleti|nehri|dagi|golu|"
                        r"okyanusu|denizi)\b",
                        normalized
                    )
                )

                if (
                    context_budget <= 0
                    or not contextual
                    or explicit_entity
                ):
                    context_budget = 0
                    continue

                context_budget -= 1
                category = classify(text, names)
                if category == "definition":
                    category = "property"

            candidates.append({
                "text": text,
                "url": url,
                "host": host,
                "authority": authority,
                "source_index": source_index,
                "position": position,
                "category": category
            })

    # Ortak anlamsal kavram ayrimi.
    from eagle_anlamsal_tur import anlamsal_tur

    tur_gruplari = {}

    for aday in candidates:
        if aday["category"] != "definition":
            continue

        tur = anlamsal_tur(aday["text"])

        if tur == "unknown":
            continue

        tur_gruplari.setdefault(tur, []).append(aday)

    if len(tur_gruplari) > 1:
        tur_kanitlari = [
            {
                "type": tur,
                "text": aday["text"],
                "source": aday["url"]
            }
            for tur, grup in tur_gruplari.items()
            for aday in grup
        ]

        return {
            **empty,
            "research_engine": "v6",
            "research_status": "entity_type_uncertain",
            "research_entity_types": sorted(tur_gruplari),
            "research_entity_evidence": tur_kanitlari,
            "answer": (
                "Kaynaklarda bu kavram icin farkli "
                "varlik turleri bulundu. Bilgileri "
                "yanlis bicimde birlestirmemek icin "
                "kesin bir aciklama sunamiyorum."
            )
        }

    # Merkezi kanit dogrulama.
    from eagle_kanit_dogrulama import celiskileri_bul

    celiskiler = celiskileri_bul(candidates)

    engellenen = {
        (e["text"], e["source"])
        for c in celiskiler
        for e in c["evidence"]
    }

    candidates = [
        c for c in candidates
        if (c["text"], c["url"]) not in engellenen
    ]

    # Prefer established sources; do not fill an answer with unsupported
    # details from arbitrary sites. Keep all candidates for conflict detection.
    trusted = [c for c in candidates if c["authority"] >= 2]
    eligible = trusted if trusted else candidates
    # Only supplement a missing function with explicitly matched,
    # independently hosted functional candidates; not arbitrary properties.
    if trusted and not any(c["category"] == "function" for c in trusted):
        functions = [c for c in candidates if c["category"] == "function"
                     and matches(kavram_norm(c["text"]), names)]
        if len({c["host"] for c in functions}) >= 2:
            eligible = trusted + [c for c in functions if c not in trusted
                                  and re.search(r"\b(?:uretir|sentezler|donusturur|saglar)\b$", kavram_norm(c["text"]))]

    definitions = [
        c for c in eligible
        if c["category"] == "definition"
    ]

    if not definitions and celiskiler:
        return {
            **empty,
            "research_engine": "v6",
            "research_status": "unresolved_conflicts",
            "research_conflicts": celiskiler,
            "answer": (
                "Kaynaklarda uyusmayan bilgiler bulundu. "
                "Guvenilir bir tanim olusturulamadi."
            )
        }

    if not definitions:
        return empty

    def rank(c):
        return (
            -c["authority"],
            -(information_score(c["text"]) - min(3, c["position"] // 12)),
            c["position"],
            c["source_index"]
        )

    def definition_rank(c):
        n = kavram_norm(c["text"])
        explicit = bool(re.search(
            r"\b(?:bir\s+(?:[a-z]+\s+){0,3}[a-z]+(?:dir|dur|tir|tur)|"
            r"(?:cuce gezegen|gezegen|organel|molekul|element|ulke|"
            r"yildiz|okyanus|hucre)(?:dir|dur|tir|tur))$", n
        ))
        subject = any(re.match(r"^" + re.escape(a) + r"(?:\s|$)", n) and not re.match(r"^" + re.escape(a) + r"\s+(?:da|de|ta|te|nin|nun|in|un)\s", n) for a in names)
        alias_definition = bool(re.search(r"\b(?:veya|ya da) (?:kisaca )?" + "(?:" + "|".join(re.escape(a) for a in sorted(names)) + r")\b", n))
        return (not (subject or alias_definition), not explicit, -c["authority"], c["position"], -information_score(c["text"]))

    # Weak evidence is not proof of an ambiguous concept.
    # Keep the evidence threshold and allow further research.
    if not trusted and len({c["host"] for c in definitions}) < 2:
        return {
            **empty,
            "research_status": "insufficient",
            "research_reason": "weak_source_only",
            "answer": (
                "Bu konu hakkında bilgi buldum ancak "
                "güvenilir kaynaklarla doğrulayamadım."
            )
        }

    chosen = [min(definitions, key=definition_rank)]
    # Without an established source, return only a provisional definition.
    if not trusted:
        eligible = []

    def facets(c):
        n = kavram_norm(c["text"])
        return {label for label, pattern in (
            ("composition", r"\b(?:bilesim|karbondioksit|azot|hidrojen|oksijen|element|gazlar)\w*"),
            ("physical", r"\b(?:sicaklik|sicakli|basinc|kutle|cap|boyut)\w*"),
            ("motion", r"\b(?:yorunge|kavusum|dolan|donus|tutulum|evre)\w*"),
            ("structure", r"\b(?:yapi|zar|iplik|nukleotit)\w*"),
            ("function", r"\b(?:enerji|atp|gorev|islev|sentez)\w*"),
        ) if re.search(pattern, n)}

    process_request = bool(re.search(r"\b(?:nasil|ne ise yarar)\b", kavram_norm(question)))
    categories = ("function", "mechanism", "property", "example") if process_request else ("function", "property", "mechanism", "example")
    for category in categories:
        group = sorted(
            (
                c for c in eligible
                if c["category"] == category
            ),
            key=rank
        )

        while group:
            covered = set().union(*(facets(x) for x in chosen))
            c = min(group, key=lambda x: (
                -x["authority"],
                -(information_score(x["text"]) - min(3, x["position"] // 12)
                  + 4 * len(facets(x) - covered)
                  + (6 if not process_request and facets(x) & {"composition", "physical", "structure"} else 0) - 4 * len(facets(x) & covered)
                  - 4 * max((similarity(x["text"], y["text"]) for y in chosen), default=0)),
                x["position"], x["source_index"]))
            group.remove(c)
            if not process_request and category == "mechanism" and facets(c) and facets(c) <= covered:
                continue
            if category == "property" and information_score(c["text"]) < 0:
                continue
            if any(
                similarity(c["text"], x["text"]) > .45
                or redundant_fact(c["text"], x["text"])
                for x in chosen
            ):
                continue

            chosen.append(c)

            if category != "property":
                break

            if sum(
                x["category"] == "property"
                for x in chosen
            ) >= 3:
                break

    urls = list(dict.fromkeys(
        c["url"] for c in chosen
    ))

    evidence = []

    # Identical text on another host is not independent verification.

    for c in chosen:
        supporting_urls = list(dict.fromkeys(
            other["url"]
            for other in candidates
            if other["host"] != c["host"]
            and kavram_norm(other["text"])
            == kavram_norm(c["text"])
        ))

        evidence.append({
            "category": c["category"],
            "text": c["text"],
            "source": c["url"],
            "matching_text_sources": supporting_urls,
            "verification_status": (
                "matching_text_only" if supporting_urls else "single_source"
            ),
            "independently_verified": False
        })

    answer = "\n\n".join(
        c["text"] + " [" +
        str(urls.index(c["url"]) + 1) + "]"
        for c in chosen
    )

    answer += (
        "\n\nKaynaklar "
        "(bağımsız doğrulama yapılmadı):\n"
    )

    answer += "\n".join(
        f"{i}. {url}"
        for i, url in enumerate(urls, 1)
    )

    sonuc = {
        "ok": True,
        "answer": answer,
        "research_engine": "v6",
        "research_status": "unverified_source_extract",
        "research_sources": [
            {
                "id": i,
                "url": url,
                "independently_verified": False
            }
            for i, url in enumerate(urls, 1)
        ],
        "research_evidence": evidence
    }

    sonuc["research_verification"] = {
        "claim_count": len(evidence),
        "matching_text_count": sum(bool(e["matching_text_sources"]) for e in evidence),
        "independently_verified_count": 0,
        "status": "not_independently_verified"
    }
    sonuc["research_conflicts"] = celiskiler

    if celiskiler:
        sonuc["research_status"] = "unresolved_conflicts"
        sonuc["answer"] += (
            "\n\nNot: Kaynaklarda birbiriyle uyusmayan "
            "sayisal bilgiler bulundu. Bu bilgiler "
            "kesin bilgi olarak sunulmadi."
        )

    return sonuc


def research_answer(question, rows, searcher, *, allow_extra=True):
    initial = list(rows or [])
    first = build_answer(question, initial)

    if first.get("research_status") in {
        "entity_type_uncertain",
        "unresolved_conflicts",
        "clarification_required"
    }:
        return first, initial

    if not allow_extra:
        return first, initial

    hosts = {
        source_info(e.get("source", ""))[0]
        for e in first.get("research_evidence", [])
    } - {""}

    if (
        first.get("ok")
        and len(hosts) >= 2
        and len(first.get("research_evidence", [])) >= 4
    ):
        return first, initial

    name = topic(question)
    # Use the confirmed encyclopedia title, not an inflected request phrase.
    for row in initial:
        if not isinstance(row, dict) or row.get("content_loaded") is not True:
            continue
        if source_info(row.get("url", ""))[0] != "tr.wikipedia.org":
            continue
        aliases = {kavram_norm(x) for x in row.get("topic_aliases", []) if isinstance(x, str)}
        if kavram_norm(name) in aliases and row.get("title"):
            name = row["title"]
            break

    if not name:
        return first, initial

    try:
        extra = list(searcher(name + " hakkında bilgi bilimsel kurumsal kaynak") or [])
    except Exception:
        first = dict(first)
        first["research_provider_failed"] = True
        return first, initial

    combined = []
    seen = set()

    for row in initial + list(extra):
        if not isinstance(row, dict):
            continue

        if row.get("content_loaded") is not True:
            continue

        url = str(row.get("url") or "")

        if not url:
            continue
        if url in seen:
            for i, old in enumerate(combined):
                if old.get("url") == url and len(str(row.get("snippet") or "")) > len(str(old.get("snippet") or "")):
                    combined[i] = row
                    break
            continue
        seen.add(url)
        combined.append(row)

    result = build_answer(question, combined) if combined else first

    # Search a singular candidate only after the original query fails.
    # Do not silently substitute a different entity in the answer.
    if result.get("research_status") in {"insufficient", "clarification_required"}:
        root = re.sub(r"(?:lar|ler)$", "", name, flags=re.I)
        if root != name and len(root) >= 3 and " " not in root:
            try:
                alternatives = list(searcher(root + " hakkında bilgi") or [])
            except Exception:
                alternatives = []
            if alternatives:
                alternative = build_answer(root + " nedir", alternatives)
                if alternative.get("ok"):
                    result["research_alternative_topic"] = root
                    result["answer"] = (
                        f"'{name}' ile '{root}' kavramını mı kastediyorsun? "
                        "Hangi anlamını araştırmamı istersin?"
                    )
                    result["ok"] = False
                    result["research_status"] = "clarification_required"
                combined.extend(row for row in alternatives if isinstance(row, dict) and row.get("content_loaded") is True)

    result["research_extra_search"] = True
    result["research_candidate_count"] = len(combined)

    return result, combined
