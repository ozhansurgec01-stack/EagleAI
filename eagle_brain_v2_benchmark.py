"""Repeatable semantic context probe, not a measure of LLM intelligence."""
from eagle_context_engine import resolve
from eagle_spor_niyeti import normalize
def conversation(subject, answer, role="assistant"):
    return [{"role":"user","text":subject},{"role":role,"text":answer,"needs_clarification":True}]
h=conversation("Orb nedir?", "1. Gök cismi\n2. Oyun nesnesi\nHangi anlamını araştırmamı istersin?", "model")
h2=conversation("Mercury nedir?", "1. Merkür gezegeni\n2. Mercury otomobil markası\nHangi anlamını araştırmamı istersin?")
h3=conversation("Java nedir?", "1. Java programlama dili\n2. Java adası\nHangi anlamını araştırmamı istersin?")
canada=[{"role":"user","text":"Kanada hakkında bilgi ver"},{"role":"assistant","text":"Kanada Kuzey Amerika'da bir ülkedir."}]
cases=[
 ("ordinal", "İkincisi", h, ["orb","oyun nesnesi"], True),
 ("numeric", "2", h, ["orb","oyun nesnesi"], True),
 ("literal", "Oyun nesnesi", h, ["orb","oyun nesnesi"], True),
 ("explicit_name", "İkincisi", h2, ["mercury","otomobil"], True),
 ("first_option", "Birincisi", h3, ["java","programlama"], True),
 ("literal_shared", "Java", h3, [], False),
 ("out_of_range", "5", h3, [], False),
 ("unrelated", "Fotosentez nedir?", h, [], False),
 ("independent_question", "Yarın saat kaçta", h, [], False),
 ("follow_property", "Başkentı nedir?", canada, ["kanada","baskent"], True),
 ("new_topic", "Japonya hakkında bilgi ver", canada, [], False),
 ("no_history", "İkincisi", [], [], False),
 ("property_chain", "Nüfusu ne kadar?", canada+[{"role":"user","text":"Başkenti nedir?"},{"role":"assistant","text":"Ottawa"}],["kanada","nufus"],True),
 ("cause_followup", "Peki neden?", canada, ["kanada","neden"], True),  # remaining generic reasoning gap
 ("ordinal_variant", "2. seçenek", h3, ["java","adas"], True),
 ("numeric_question", "2?", h3, ["java","adas"], True),
]
def context_probe():
    pass_count=0
    for name,q,history,words,inherited in cases:
     r=resolve(q,history)
     ok=r.inherited==inherited and all(w in normalize(r.resolved) for w in words)
     pass_count+=ok
     print(f"{name:22} {'PASS' if ok else 'FAIL'} | {r.resolved} | inherited={r.inherited}")
    print("TOTAL",pass_count,len(cases))

# Optional real-model probe. Only invoked explicitly: may use a configured
# external model and incur charges. All inputs are synthetic, no personal data.
def live_probe():
    from eagle_brain_v2 import configured_model, plan
    model = configured_model()
    if model is None:
        print("LIVE MODEL: NOT TESTED (configure EAGLE_BRAIN_V2 and provider)")
        return
    samples = [
        ("Anlama / görüş", "Sence EagleAI hazır cevap ezberlemek yerine nasıl daha akıllı olabilir?", []),
        ("Bağlam / araştırma", "Peki bunun oluşma nedeni nedir?", [
            {"role":"user","text":"Kuzey ışıklarını anlat."},
            {"role":"assistant","text":"Kuzey ışıkları kutup bölgelerinde görülebilen ışık olaylarıdır."}]),
        ("Karşılaştırma", "Mitokondri ile ribozom arasındaki farklar nelerdir?", []),
        ("Belirsizlik", "İkincisi", []),
    ]
    for name, question, history in samples:
        try:
            result = plan(question, history, model)
            print("LIVE", name, "|", result)
        except Exception as exc:
            print("LIVE", name, "| provider/response error:", type(exc).__name__)
    # Evidence fixture, real model output: review paraphrases manually.
    rows = {"Mitokondri nedir?":[{"title":"Mitokondri","url":"https://tr.wikipedia.org/wiki/Mitokondri",
        "content_loaded":True,"snippet":"Mitokondri bir organeldir. Mitokondri hücrede enerji üretiminde görev alır."}],
        "Ribozom nedir?":[{"title":"Ribozom","url":"https://tr.wikipedia.org/wiki/Ribozom",
        "content_loaded":True,"snippet":"Ribozom protein sentezinin gerçekleştiği bir hücresel yapıdır."}]}
    # Use the fixed evidence path to separate synthesis ability from search quality.
    from eagle_arastirma_motoru_v6 import build_answer
    from eagle_brain_v2 import synthesize
    for q, evidence in rows.items():
        result = synthesize(q, build_answer(q, evidence), model)
        print("LIVE synthesis", q, "|", result.get("brain_mode", "extractive_fallback"), "|", result.get("answer"))
    print("Review live plans and answers against the questions/evidence; no automatic intelligence score.")

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live-model", action="store_true", help="Probe explicitly configured model with synthetic prompts")
    args = parser.parse_args()
    context_probe()
    if args.live_model:
        live_probe()
