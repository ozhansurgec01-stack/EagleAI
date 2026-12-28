import unittest
from unittest.mock import patch

from eagle_teacher import open_research
from eagle_teacher.causal_research import Collector, extract
from eagle_teacher.component_operations import extract_page_component_evidence
from eagle_teacher.document_provider import document_group, read_document
from eagle_teacher.pdf_provider import pdf_group

DAY = "2026-12-28"
QUESTION = (
    "Bir klima soğutma çevrimini nasıl gerçekleştirir? "
    "Kompresör, kondenser, genleşme vanası ve evaporatörün "
    "görevlerini ve birbirleriyle ilişkisini açıkla."
)

EPA_PDF = (
    "https://www.epa.gov/sites/default/files/2017-12/documents/"
    "refrigeratedcondenserschapter_7thedition_final.pdf#page=7"
)
NORTHWESTERN = (
    "https://qrg.northwestern.edu/thermo/design-library/refrig/refrig.html"
)

PAGE_A = [
    "Heat absorbed from the gas stream evaporates the liquid coolant (refrigerant).",
    "Next, the refrigerant (now in vapor phase) is compressed to a higher "
    "temperature and pressure by the system compressor.",
    "Then, the superheated refrigerant vapor is condensed, rejecting its "
    "sensible and latent heat in the condenser.",
    "Subsequently, the liquid refrigerant flows from the condenser through "
    "the expansion valve, where pressure and temperature are reduced to "
    "those in the evaporator, thus completing the cycle.",
]

PAGE_B = [
    "The cooler (also known as the condenser) rejects heat to the surroundings.",
    "The high-pressure, saturated liquid is throttled down to a lower pressure "
    "from state S2 to state S3.",
    "The working fluid absorbs heat from the surroundings which we intend to cool.",
    "Since this process involves a change of phase from liquid to vapor, this "
    "device is often called the evaporator.",
    "The same compressor that will achieve high pressure at its outlet.",
]


class HvacComponentEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.request = open_research.parse_natural_research(QUESTION)
        self.assertIsNotNone(self.request)
        self.assertTrue(self.request.components)

    def test_explicit_component_statements_are_extracted(self):
        cases = (
            (PAGE_A[1], "compressor|compression"),
            (PAGE_B[4], "compressor|compression"),
            (PAGE_A[2], "condenser|heat_rejection"),
            (PAGE_B[0], "condenser|heat_rejection"),
            (PAGE_A[3], "expansion valve|pressure_reduction"),
            (PAGE_B[1], "expansion valve|pressure_reduction"),
        )
        for passage, expected in cases:
            with self.subTest(passage=passage):
                self.assertIn(
                    ("component_operation", expected, True),
                    extract(self.request, passage),
                )

    def test_evaporator_requires_heat_absorption_and_named_device_in_same_page(self):
        self.assertEqual(
            extract_page_component_evidence(self.request, [PAGE_A[0], PAGE_A[3]]),
            [("component_operation", "evaporator|heat_absorption", True)],
        )
        self.assertEqual(
            extract_page_component_evidence(self.request, [PAGE_B[2], PAGE_B[3]]),
            [("component_operation", "evaporator|heat_absorption", True)],
        )
        self.assertEqual(
            extract_page_component_evidence(self.request, [PAGE_B[2]]),
            [],
        )
        self.assertEqual(
            extract_page_component_evidence(
                self.request,
                ["Heat absorbed from the room evaporates the liquid.",
                 "The evaporator is one component of a machine."],
            ),
            [],
        )
        self.assertEqual(
            extract_page_component_evidence(
                self.request,
                ["The refrigerant absorbs heat in the evaporator."],
            ),
            [],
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
        from eagle_teacher.component_operations import extract_cycle_sequence
        self.assertIn(expected, extract_cycle_sequence(self.request, " ".join(PAGE_A)))
        self.assertIn(expected, extract_cycle_sequence(self.request, " ".join(PAGE_B)))
        self.assertEqual(
            extract_cycle_sequence(
                self.request,
                "The compressor, condenser, expansion valve, and evaporator "
                "are four parts of a refrigeration system.",
            ),
            [],
        )

    def test_search_is_not_complete_after_only_one_component_is_verified(self):
        collector = Collector(self.request, DAY)
        collector.page(EPA_PDF, "US EPA", [PAGE_A[1]])
        collector.page(NORTHWESTERN, "Northwestern University", [PAGE_B[4]])
        self.assertFalse(collector.resolved())

    def test_textbook_noun_phrases_and_passive_agents_are_supported(self):
        cases = (
            ("Isentropic compression in a compressor.", "compressor|compression"),
            ("Constant-pressure heat rejection in a condenser.", "condenser|heat_rejection"),
            ("Throttling in an expansion valve.", "expansion valve|pressure_reduction"),
            ("Constant-pressure heat absorption in an evaporator.", "evaporator|heat_absorption"),
            ("Refrigerant vapor is compressed by a compressor.", "compressor|compression"),
            (
                "The superheated refrigerant vapor is condensed, rejecting "
                "its sensible and latent heat in the condenser.",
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
        passages = [
            "The low-pressure refrigerant vapor is compressed by the compressor.",
            "The vapor is condensed, rejecting heat in the condenser.",
            "The liquid then flows through the expansion valve.",
            "Heat absorbed from the gas stream evaporates the liquid coolant.",
            "The liquid flows to the evaporator, thus completing the cycle.",
        ]
        collector = Collector(self.request, DAY)
        collector.page(EPA_PDF, "US EPA", passages)
        self.assertIn(
            (
                "component_sequence",
                "compressor>condenser>expansion valve>evaporator>compressor",
            ),
            collector.rows,
        )

    def test_approved_pdf_and_html_sources_share_publisher_policy(self):
        self.assertEqual(pdf_group(EPA_PDF), "US EPA")
        self.assertEqual(document_group(EPA_PDF), "US EPA")
        page_eight = EPA_PDF.replace("#page=7", "#page=8")
        self.assertEqual(pdf_group(page_eight), "US EPA")
        self.assertEqual(document_group(page_eight), "US EPA")
        self.assertIsNone(pdf_group(EPA_PDF.replace("#page=7", "#zoom=150")))
        self.assertEqual(document_group(NORTHWESTERN), "Northwestern University")
        self.assertIsNone(pdf_group("https://untrusted.example/manual.pdf"))
        with patch("eagle_teacher.provider.fetch_html", return_value="<p>Northwestern</p>") as fetch:
            read_document(NORTHWESTERN, timeout=2)
        self.assertEqual(
            fetch.call_args.kwargs["group_for"](NORTHWESTERN),
            "Northwestern University",
        )

    def test_search_discovery_uses_document_policy_including_pdfs(self):
        with patch("eagle_derin_arastirma.search_web", return_value=[]) as search:
            open_research.existing_search("vapor compression refrigeration cycle", "en-US")
        policy = search.call_args.kwargs["url_policy"]
        self.assertEqual(policy(EPA_PDF), "US EPA")
        self.assertEqual(policy(NORTHWESTERN), "Northwestern University")
        self.assertIsNone(policy("https://untrusted.example/manual.pdf"))
        with patch("eagle_derin_arastirma.search_web", return_value=[]) as general_search:
            open_research.existing_search("Example Pump how it works", "en-US")
        self.assertIsNone(general_search.call_args.kwargs["url_policy"](EPA_PDF))
        self.assertEqual(
            general_search.call_args.kwargs["url_policy"](NORTHWESTERN),
            "Northwestern University",
        )

    def test_two_publishers_must_support_all_four_roles_and_cycle_order(self):
        pages = {EPA_PDF: PAGE_A, NORTHWESTERN: PAGE_B}

        def search(_query, _locale):
            return [{"url": EPA_PDF}, {"url": NORTHWESTERN}]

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
            {"US EPA", "Northwestern University"},
        )
        self.assertIn("Kompresör:", result["answer"])
        self.assertIn("Kondenser:", result["answer"])
        self.assertIn("Genleşme vanası:", result["answer"])
        self.assertIn("Evaporatör:", result["answer"])
        self.assertIn("kompresöre geri döner", result["answer"])


if __name__ == "__main__":
    unittest.main()
