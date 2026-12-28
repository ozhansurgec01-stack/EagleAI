import unittest
from unittest.mock import patch

from eagle_teacher import open_research
from eagle_teacher.causal_research import extract
from eagle_teacher.document_provider import document_group
from eagle_teacher.pdf_provider import pdf_group

DAY = "2026-12-28"
QUESTION = (
    "Bir klima soğutma çevrimini nasıl gerçekleştirir? "
    "Kompresör, kondenser, genleşme vanası ve evaporatörün "
    "görevlerini ve birbirleriyle ilişkisini açıkla."
)

EPA = "https://www.epa.gov/sites/default/files/documents/Refrigeration_101.pdf"
PURDUE = (
    "https://engineering.purdue.edu/CFDLAB/class/me300/filesSpring06/"
    "me300_notes_week5.pdf#page=34"
)

PAGE_A = [
    "The compressor compresses the refrigerant vapor.",
    "The condenser rejects heat to the surroundings.",
    "The expansion valve reduces refrigerant pressure.",
    "The evaporator absorbs heat from the cooled space.",
    "The refrigerant flows from the compressor to the condenser, then "
    "through the expansion valve to the evaporator, and returns to the compressor.",
]

PAGE_B = [
    "Refrigerant vapor is compressed to a higher pressure by the system compressor.",
    "Heat is rejected by the condenser as the refrigerant condenses.",
    "Liquid refrigerant is throttled through the expansion valve, reducing pressure.",
    "The evaporator removes heat from the refrigerated space.",
    "The refrigerant is compressed by the compressor, next enters the condenser, "
    "passes through the expansion valve, reaches the evaporator, and then "
    "flows back to the compressor.",
]


class HvacComponentEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.request = open_research.parse_natural_research(QUESTION)
        self.assertIsNotNone(self.request)
        self.assertTrue(self.request.components)

    def test_active_and_passive_component_statements_are_extracted(self):
        cases = (
            (PAGE_A[0], "compressor|compression"),
            (PAGE_B[0], "compressor|compression"),
            (PAGE_A[1], "condenser|heat_rejection"),
            (PAGE_B[1], "condenser|heat_rejection"),
            (PAGE_A[2], "expansion valve|pressure_reduction"),
            (PAGE_B[2], "expansion valve|pressure_reduction"),
            (PAGE_A[3], "evaporator|heat_absorption"),
            (PAGE_B[3], "evaporator|heat_absorption"),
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
        self.assertIn(
            (
                "component_sequence",
                "compressor>condenser>expansion valve>evaporator>compressor",
                True,
            ),
            extract(self.request, PAGE_A[-1]),
        )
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
        collector.page(EPA, "US EPA", [PAGE_A[0]])
        collector.page(PURDUE, "Purdue University", [PAGE_B[0]])
        self.assertFalse(collector.resolved())

    def test_textbook_noun_phrases_and_passive_agents_are_supported(self):
        cases = (
            ("Isentropic compression in a compressor.", "compressor|compression"),
            ("Constant-pressure heat rejection in a condenser.", "condenser|heat_rejection"),
            ("Throttling in an expansion device.", "expansion valve|pressure_reduction"),
            ("Constant-pressure heat absorption in an evaporator.", "evaporator|heat_absorption"),
            ("Refrigerant vapor is compressed by a compressor.", "compressor|compression"),
            ("Liquid refrigerant passes through a metering pressure-reducing capillary tube.", "expansion valve|pressure_reduction"),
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
        collector.page(EPA, "US EPA", passages)
        self.assertIn(
            (
                "component_sequence",
                "compressor>condenser>expansion valve>evaporator>compressor",
            ),
            collector.rows,
        )

    def test_approved_pdf_sources_pass_the_same_document_policy(self):
        self.assertEqual(pdf_group(EPA), "US EPA")
        self.assertEqual(document_group(EPA), "US EPA")
        self.assertEqual(pdf_group(EPA + "#page=21"), "US EPA")
        self.assertEqual(document_group(EPA + "#page=21"), "US EPA")
        self.assertIsNone(pdf_group(EPA + "#zoom=150"))
        self.assertEqual(
            document_group("https://handbook.ashrae.org/Handbooks/R26/SI/R26_Ch17/r26_ch17_si.aspx"),
            "ASHRAE",
        )
        self.assertEqual(pdf_group(PURDUE), "Purdue University")
        self.assertEqual(document_group(PURDUE), "Purdue University")
        self.assertIsNone(
            pdf_group("https://untrusted.example/manual.pdf")
        )

    def test_search_discovery_uses_document_policy_including_pdfs(self):
        with patch("eagle_derin_arastirma.search_web", return_value=[]) as search:
            open_research.existing_search("vapor compression refrigeration cycle", "en-US")
        policy = search.call_args.kwargs["url_policy"]
        self.assertEqual(policy(EPA), "US EPA")
        self.assertEqual(policy(PURDUE), "Purdue University")
        self.assertIsNone(policy("https://untrusted.example/manual.pdf"))
        with patch("eagle_derin_arastirma.search_web", return_value=[]) as general_search:
            open_research.existing_search("Example Pump how it works", "en-US")
        self.assertIsNone(
            general_search.call_args.kwargs["url_policy"](EPA)
        )

    def test_two_publishers_must_support_all_four_roles_and_cycle_order(self):
        pages = {EPA: PAGE_A, PURDUE: PAGE_B}

        def search(_query, _locale):
            return [{"url": EPA}, {"url": PURDUE}]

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
            {"US EPA", "Purdue University"},
        )
        self.assertIn("Kompresör:", result["answer"])
        self.assertIn("Kondenser:", result["answer"])
        self.assertIn("Genleşme vanası:", result["answer"])
        self.assertIn("Evaporatör:", result["answer"])
        self.assertIn("kompresöre geri döner", result["answer"])


if __name__ == "__main__":
    unittest.main()
