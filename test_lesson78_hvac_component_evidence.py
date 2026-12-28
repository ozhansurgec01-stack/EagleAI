import unittest
from unittest.mock import patch

from eagle_teacher import open_research
from eagle_teacher.causal_research import extract
from eagle_teacher.document_provider import document_group, read_document
from eagle_teacher.pdf_provider import pdf_group

DAY = "2026-12-28"
QUESTION = (
    "Bir klima soğutma çevrimini nasıl gerçekleştirir? "
    "Kompresör, kondenser, genleşme vanası ve evaporatörün "
    "görevlerini ve birbirleriyle ilişkisini açıkla."
)

NPTEL = (
    "https://archive.nptel.ac.in/content/storage2/courses/112106133/"
    "Module_6/6_Simple_Vapor_Compression_RS.pdf#page=1"
)
ENERGY_AIR = "https://energyeducation.ca/encyclopedia/Air_conditioner"
ENERGY_HEAT = "https://energyeducation.ca/encyclopedia/Heat_pump"

PAGE_A = [
    "The low-temperature, low-pressure vapor at state B is compressed by a "
    "compressor to high-temperature and high-pressure vapor at state C.",
    "Heat rejection in condenser at constant pressure.",
    "An irreversible adiabatic expansion of vapor through the expansion valve.",
    "Here, the vapor is throttled down to a low-pressure liquid and passed on "
    "to an evaporator, where it absorbs heat from the surroundings and "
    "vaporizes into low-pressure vapor at state B. The cycle then repeats.",
]

PAGE_B = [
    "A cold liquid refrigerant absorbs heat from the hotter room in the "
    "evaporator, cooling the room down.",
    "The refrigerant then changes phase to a gas and is put through a "
    "compressor to increase its temperature.",
    "Refrigerant then passes through the condenser coils, transferring heat "
    "from the refrigerant to the outside air.",
    "Refrigerant expands in order to decrease its pressure and cool down to "
    "below the room's temperature to repeat the cycle again.",
]

PAGE_C = [
    "Liquid refrigerant absorbs heat in the evaporator from the outdoor air, "
    "turning into a gas.",
    "The refrigerant is put through a compressor, which raises the pressure "
    "of the gas, increasing its temperature.",
    "The hot gas flows through condenser coils inside the space to be heated; "
    "it transfers heat to the room and condenses back into a liquid.",
    "The liquid finally flows back through a valve that reduces its pressure "
    "in order to cool it down so it can repeat the cycle.",
]


class HvacComponentEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.request = open_research.parse_natural_research(QUESTION)
        self.assertIsNotNone(self.request)
        self.assertTrue(self.request.components)

    def test_active_and_passive_component_statements_are_extracted(self):
        cases = (
            (PAGE_A[0], "compressor|compression"),
            (PAGE_B[1], "compressor|compression"),
            (PAGE_A[1], "condenser|heat_rejection"),
            (PAGE_B[2], "condenser|heat_rejection"),
            (PAGE_A[2], "expansion valve|pressure_reduction"),
            (PAGE_C[3], "expansion valve|pressure_reduction"),
            (PAGE_A[3], "evaporator|heat_absorption"),
            (PAGE_B[0], "evaporator|heat_absorption"),
        )
        for passage, expected in cases:
            with self.subTest(passage=passage):
                self.assertIn(
                    ("component_operation", expected, True),
                    extract(self.request, passage),
                )

    def test_negated_or_uncertain_component_claims_are_rejected(self):
        for passage in (
            "The compressor might compress the refrigerant vapor.",
            "The expansion valve does not reduce refrigerant pressure.",
            "The condenser may reject heat to the surroundings.",
            "The evaporator never absorbs heat from the cooled space.",
        ):
            with self.subTest(passage=passage):
                self.assertEqual(extract(self.request, passage), [])

    def test_cycle_sequence_requires_explicit_flow_and_return(self):
        expected = (
            "component_sequence",
            "compressor>condenser>expansion valve>evaporator>compressor",
            True,
        )
        self.assertIn(expected, extract(self.request, " ".join(PAGE_A)))
        self.assertIn(expected, extract(self.request, " ".join(PAGE_B)))
        self.assertEqual(
            extract(
                self.request,
                "The compressor, condenser, expansion valve, and evaporator "
                "are four parts of a refrigeration system.",
            ),
            [],
        )

    def test_search_is_not_complete_after_only_one_component_is_verified(self):
        from eagle_teacher.causal_research import Collector

        collector = Collector(self.request, DAY)
        collector.page(NPTEL, "NPTEL", [PAGE_A[0]])
        collector.page(ENERGY_AIR, "Energy Education", [PAGE_B[1]])
        self.assertFalse(collector.resolved())

    def test_textbook_noun_phrases_and_passive_agents_are_supported(self):
        cases = (
            ("Isentropic compression in a compressor.", "compressor|compression"),
            ("Constant-pressure heat rejection in a condenser.", "condenser|heat_rejection"),
            ("Throttling in an expansion device.", "expansion valve|pressure_reduction"),
            ("Constant-pressure heat absorption in an evaporator.", "evaporator|heat_absorption"),
            ("Refrigerant vapor is compressed by a compressor.", "compressor|compression"),
            ("Liquid refrigerant passes through a metering pressure-reducing capillary tube.", "expansion valve|pressure_reduction"),
            (
                "The condenser receives superheated vapor, removes the superheat, "
                "and then liquefies the refrigerant.",
                "condenser|heat_rejection",
            ),
        )
        for passage, expected in cases:
            with self.subTest(passage=passage):
                self.assertIn(
                    ("component_operation", expected, True),
                    extract(self.request, passage),
                )

    def test_cycle_sequence_can_be_read_across_source_sentences(self):
        from eagle_teacher.causal_research import Collector

        passages = [
            "The low-pressure refrigerant vapor is compressed by the compressor.",
            "The vapor is condensed and rejects heat in the condenser.",
            "The liquid then passes through the expansion valve.",
            "The refrigerant enters the evaporator, absorbs heat, and vaporizes.",
            "The cycle then repeats.",
        ]
        collector = Collector(self.request, DAY)
        collector.page(NPTEL, "NPTEL", passages)
        self.assertIn(
            (
                "component_sequence",
                "compressor>condenser>expansion valve>evaporator>compressor",
            ),
            collector.rows,
        )

    def test_approved_pdf_and_html_sources_share_publisher_policy(self):
        self.assertEqual(pdf_group(NPTEL), "NPTEL")
        self.assertEqual(document_group(NPTEL), "NPTEL")
        page_four = NPTEL.replace("#page=1", "#page=4")
        self.assertEqual(pdf_group(page_four), "NPTEL")
        self.assertEqual(document_group(page_four), "NPTEL")
        self.assertIsNone(pdf_group(NPTEL + "#zoom=150"))
        self.assertEqual(document_group(ENERGY_AIR), "Energy Education")
        self.assertEqual(document_group(ENERGY_HEAT), "Energy Education")
        self.assertIsNone(pdf_group("https://untrusted.example/manual.pdf"))
        with patch("eagle_teacher.provider.fetch_html", return_value="<p>Energy Education</p>") as fetch:
            read_document(ENERGY_AIR, timeout=2)
        self.assertEqual(
            fetch.call_args.kwargs["group_for"](ENERGY_AIR),
            "Energy Education",
        )

    def test_search_discovery_uses_document_policy_including_pdfs(self):
        with patch("eagle_derin_arastirma.search_web", return_value=[]) as search:
            open_research.existing_search("vapor compression refrigeration cycle", "en-US")
        policy = search.call_args.kwargs["url_policy"]
        self.assertEqual(policy(NPTEL), "NPTEL")
        self.assertEqual(policy(ENERGY_AIR), "Energy Education")
        self.assertIsNone(policy("https://untrusted.example/manual.pdf"))
        with patch("eagle_derin_arastirma.search_web", return_value=[]) as general_search:
            open_research.existing_search("Example Pump how it works", "en-US")
        self.assertIsNone(general_search.call_args.kwargs["url_policy"](NPTEL))
        self.assertEqual(
            general_search.call_args.kwargs["url_policy"](ENERGY_AIR),
            "Energy Education",
        )

    def test_two_publishers_must_support_all_four_roles_and_cycle_order(self):
        pages = {NPTEL: PAGE_A, ENERGY_AIR: PAGE_B, ENERGY_HEAT: PAGE_C}

        def search(_query, _locale):
            return [{"url": NPTEL}, {"url": ENERGY_AIR}, {"url": ENERGY_HEAT}]

        def fetch(url):
            return "".join("<p>" + item + "</p>" for item in pages[url])

        result = open_research.run(
            self.request,
            as_of=DAY,
            web_enabled=True,
            searcher=search,
            fetch=fetch,
            budget=8,
            max_pages=6,
            max_searches=4,
        )

        self.assertTrue(result["ok"], result.get("answer"))
        self.assertEqual(
            result["verification_status"],
            "two_publisher_typed_agreement",
        )
        self.assertEqual(
            result["teacher_self_review"]["status"],
            "passed",
        )
        claims = {
            (row["relation"], row["value"])
            for row in result["research_causal_claims"]
        }
        self.assertEqual(
            claims,
            {
                ("component_operation", "compressor|compression"),
                ("component_operation", "condenser|heat_rejection"),
                ("component_operation", "expansion valve|pressure_reduction"),
                ("component_operation", "evaporator|heat_absorption"),
                (
                    "component_sequence",
                    "compressor>condenser>expansion valve>evaporator>compressor",
                ),
            },
        )
        self.assertEqual(
            {source["title"] for source in result["research_sources"]},
            {"NPTEL", "Energy Education"},
        )
        self.assertIn("Kompresör:", result["answer"])
        self.assertIn("Kondenser:", result["answer"])
        self.assertIn("Genleşme vanası:", result["answer"])
        self.assertIn("Evaporatör:", result["answer"])
        self.assertIn("kompresöre geri döner", result["answer"])


if __name__ == "__main__":
    unittest.main()
