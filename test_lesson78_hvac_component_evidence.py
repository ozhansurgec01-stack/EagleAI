import unittest
from unittest.mock import patch

from eagle_teacher import open_research
from eagle_teacher.causal_research import Collector, extract
from eagle_teacher.component_operations import (
    extract_cycle_sequence,
    extract_page_component_evidence,
)
from eagle_teacher.document_provider import document_group, read_document
from eagle_teacher.pdf_provider import pdf_group
from eagle_teacher.source_quality import assess as assess_source_quality

DAY = "2026-12-28"
QUESTION = (
    "Bir klima soğutma çevrimini nasıl gerçekleştirir? "
    "Kompresör, kondenser, genleşme vanası ve evaporatörün "
    "görevlerini ve birbirleriyle ilişkisini açıkla."
)

BCAMPUS = (
    "https://pressbooks.bccampus.ca/thermo1/chapter/"
    "6-2-refrigerator-and-heat-pump/"
)
CSJMU_PDF = (
    "https://gyansanchay.csjmu.ac.in/wp-content/uploads/2022/02/"
    "Unit-6-Refrigeration-Air-Conditioning.pdf#page=4"
)

PAGE_A = [
    "A refrigerator is a cyclic device, which absorbs heat from a heat sink "
    "and reject heat to a heat source by consuming work.",
    "A typical vapour-compression refrigeration system consists of mainly "
    "four pieces of equipment, as shown in Figure 6.2.1.",
    "An evaporator, through which the low-pressure, low-temperature "
    "refrigerant absorbs heat from a heat sink and changes from a two-phase "
    "mixture to a saturated or superheated vapour.",
    "A compressor, which is used to increase the pressure and temperature "
    "of the refrigerant vapour by consuming work.",
    "A condenser, through which heat is rejected to a heat source. At the "
    "exit of the condenser, the refrigerant is typically a two-phase mixture "
    "or a liquid.",
    "An expansion valve, which is used to reduce the pressure and temperature "
    "of the refrigerant in order to achieve a liquid-vapour mixture of "
    "desirable quality at the exit of the expansion valve.",
]

PAGE_B = [
    "EVAPORATOR: In the evaporator the refrigerant absorbs the heat from "
    "the object to be cooled and itself gets heated up.",
    "COMPRESSOR: The vapour refrigerant is compressed at a very high pressure "
    "and temperature. It then passes through the condenser coil.",
    "CONDENSER: While passing through the condenser the refrigerant rejects "
    "heat either to air or to surrounding water which gets heated up.",
    "EXPANSION VALVE: The expansion valve cools down the refrigerant to a low "
    "temperature and also reduces the pressure.",
    "Part 1: Compression: In this stage, the refrigerant enters the compressor "
    "as a gas under low pressure and having a low temperature. Then, the "
    "refrigerant is compressed, so the fluid leaves the compressor under high "
    "pressure and with a high temperature.",
    "Part 2: Condensation: The high pressure, high temperature gas releases "
    "heat energy and condenses inside the condenser portion of the system. "
    "The condenser is in contact with the hot reservoir of the refrigeration system.",
    "Part 3: Throttling or Expansion Valve: The liquid refrigerant is pushed "
    "through a throttling valve, which causes it to expand. As a result, the "
    "refrigerant now has low pressure and lower temperature, while still being "
    "in the liquid phase.",
    "Part 4: Evaporation: The low pressure, low temperature refrigerant enters "
    "the evaporator, which is in contact with the cold reservoir. Because a "
    "low pressure is maintained, the refrigerant is able to boil at a low "
    "temperature. So, the liquid absorbs heat from the cold reservoir and "
    "evaporates. The refrigerant leaves the evaporator as a low temperature, "
    "low pressure gas and is taken into the compressor again, back at the "
    "beginning of the cycle.",
]


class HvacComponentEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.request = open_research.parse_natural_research(QUESTION)
        self.assertIsNotNone(self.request)
        self.assertTrue(self.request.components)

    def test_explicit_component_statements_are_extracted(self):
        cases = (
            (PAGE_A[2], "evaporator|heat_absorption"),
            (PAGE_A[3], "compressor|compression"),
            (PAGE_A[4], "condenser|heat_rejection"),
            (PAGE_A[5], "expansion valve|pressure_reduction"),
            (PAGE_B[0], "evaporator|heat_absorption"),
            (PAGE_B[1], "compressor|compression"),
            (PAGE_B[2], "condenser|heat_rejection"),
            (PAGE_B[3], "expansion valve|pressure_reduction"),
            ("COMPRESSOR: The vapour refrigerant is compressed at high pressure and temperature.", "compressor|compression"),
        )
        for passage, expected in cases:
            with self.subTest(passage=passage):
                self.assertIn(
                    ("component_operation", expected, True),
                    extract(self.request, passage),
                )

    def test_evaporator_requires_full_same_publisher_cycle_context(self):
        expected = {
            ("component_operation", "compressor|compression", True),
            ("component_operation", "condenser|heat_rejection", True),
            ("component_operation", "expansion valve|pressure_reduction", True),
            ("component_operation", "evaporator|heat_absorption", True),
        }
        expected_a = expected - {
            ("component_operation", "condenser|heat_rejection", True),
        }
        self.assertTrue(expected_a <= set(extract_page_component_evidence(self.request, PAGE_A)))
        self.assertTrue(expected <= set(extract_page_component_evidence(self.request, PAGE_B)))
        clipped_bccampus = [
            "A refrigerator is a cyclic device, which absorbs heat from a heat sink and reject heat to a heat source by consuming work.",
            "A typical vapour-compression refrigeration system consists of mainly four pieces of equipment.",
            "An evaporator, through which the low-pressure, low-temperature refrigerant absorbs heat from a heat sink and changes from a two-phase mixture to a saturated/superheated vapour.",
            "A compressor, which is used to increase the pressure and temperature of the refrigerant vapour by consuming work.",
            "A condenser, through which heat is rejected to a heat source (e.g. kitchen or outdoor air).",
            "An expansion valve, which is used to reduce the pressure and temperature of the refrigerant.",
        ]
        self.assertIn(
            ("component_operation", "condenser|heat_rejection", True),
            extract_page_component_evidence(self.request, clipped_bccampus),
        )
        self.assertEqual(
            extract_page_component_evidence(self.request, [PAGE_B[0]]),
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

    def test_hvac_component_passages_count_as_direct_explanations(self):
        passages = [
            "The refrigerant is compressed at high pressure by the compressor.",
            "The condenser rejects heat to the outside air.",
            "The evaporator absorbs heat from the cooled space.",
            "The expansion valve reduces the refrigerant pressure.",
        ]
        quality = assess_source_quality(self.request, passages)
        self.assertGreaterEqual(quality["direct_explanation_passages"], 4)

    def test_collector_keeps_every_required_hvac_claim_beyond_generic_cap(self):
        collector = Collector(self.request, DAY)
        values = (
            ("component_operation", "compressor|compression"),
            ("component_operation", "condenser|condensation"),
            ("component_operation", "condenser|heat_rejection"),
            ("component_operation", "expansion valve|pressure_reduction"),
            ("component_operation", "evaporator|heat_absorption"),
            ("component_sequence", "compressor>condenser>expansion valve>evaporator>compressor"),
        )
        for index, key in enumerate(values):
            collector.rows[key].append({
                "value": key[1],
                "group": "Publisher " + str(index % 2),
                "url": "https://example.org/source-" + str(index % 2),
                "date": DAY,
                "passage": "explicit supported HVAC evidence",
                "fingerprint": str(index),
                "positive": True,
            })

        with patch(
            "eagle_teacher.causal_research.reconcile_causal",
            side_effect=lambda request, rows: ("corroborated", [], rows),
        ), patch(
            "eagle_teacher.causal_research.render_line",
            return_value="verified HVAC fact",
        ), patch(
            "eagle_teacher.causal_research.review",
            side_effect=lambda result, *args, **kwargs: result,
        ):
            result = {"teacher_open_research": {}}
            collector.apply(result)

        retained = {
            (claim["relation"], claim["value"])
            for claim in result["research_causal_claims"]
        }
        self.assertEqual(retained, set(values))
        self.assertEqual(
            result["teacher_open_research"]["component_apply_outcome"]["status"],
            "complete",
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

    def test_cycle_sequence_requires_explicit_order_and_return(self):
        expected = (
            "component_sequence",
            "compressor>condenser>expansion valve>evaporator>compressor",
            True,
        )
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

    def test_parenthetical_example_does_not_hide_condenser_operation(self):
        passage = (
            "A condenser, through which heat is rejected to a heat source "
            "(e.g. kitchen or outdoor air)."
        )
        self.assertIn(
            ("component_operation", "condenser|heat_rejection", True),
            extract(self.request, passage),
        )

    def test_bccampus_cycle_list_allows_intervening_explanatory_prose(self):
        expected = (
            "component_sequence",
            "compressor>condenser>expansion valve>evaporator>compressor",
            True,
        )
        intervening = " ".join(
            "Heat absorbed by the refrigerant is transferred through the cycle."
            for _ in range(12)
        )
        page = [PAGE_A[0], intervening, *PAGE_A[1:]]
        self.assertIn(expected, extract_cycle_sequence(self.request, " ".join(page)))

    def test_collector_splits_long_publisher_blocks_into_bounded_sentences(self):
        long_block = PAGE_B[2] + " " + ("Additional unrelated technical detail. " * 12)
        self.assertGreater(len(long_block), 320)
        collector = Collector(self.request, DAY)
        collector.page(
            CSJMU_PDF,
            "Chhatrapati Shahu Ji Maharaj University",
            [long_block],
        )
        self.assertIn(
            ("component_operation", "condenser|heat_rejection"),
            collector.rows,
        )

    def test_actual_live_reader_passages_produce_two_publisher_cycle_evidence(self):
        # Exact clauses printed by the PR-only live source-reader diagnostic.
        live_bccampus = [
            "A refrigerator is a cyclic device, which absorbs heat from a heat sink and reject heat to a heat source by consuming work.",
            "A typical vapour-compression refrigeration system consists of mainly four pieces of equipment, as shown in Figure 6.2.1.",
            "An evaporator, through which the low-pressure, low-temperature refrigerant absorbs heat from a heat sink (e.g. a freezer compartment or a space to be refrigerated) and changes from a two-phase mixture to a saturated or superheated vapour.",
            "A compressor, which is used to increase the pressure and temperature of the refrigerant vapour by consuming work.",
            "A condenser, through which heat is rejected to a heat source (e.g. kitchen or outdoor air).",
            "At the exit of the condenser, the refrigerant is typically a two-phase mixture or a liquid.",
            "An expansion valve, which is used to reduce the pressure and temperature of the refrigerant in order to achieve a liquid-vapour mixture of desirable quality at the exit of the expansion valve.",
        ]
        live_csjmu = [
            "EVAPORATOR: In the evaporator the refrigerant absorbs the heat from the object to be cooled and itself gets heated up.",
            "The vapour refrigerant then returns to the compressor.",
            "COMPRESSOR: The vapour refrigerant is compressed at a very high pressure and temperature.",
            "It than passes through the condenser coil.",
            "CONDENSER: While passing through the condenser the refrigerant rejects heat either to air or to surrounding water which gets heated up.",
            "This high pressure colder refrigerant then passes through the expansion valve.",
            "EXPANSION VALVE: The expansion valve cools down the refrigerant to a low temperature and also reduces the pressure.",
            "It can be adjusted to control the temperature and pressure to which the refrigerant goes to the evaporator.",
            "The cool refrigerant is now ready to absorb heat from the hot objects while passes through the evaporator.",
            "Vapour compression refrigeration system Part 1: Compression: In this stage, the refrigerant enters the compressor as a gas under low pressure and having a low temperature.",
            "Then, the refrigerant is compressed, so the fluid leaves the compressor under high pressure and with a high temperature.",
            "Part 2: Condensation: The high pressure, high temperature gas releases heat energy and condenses inside the condenser portion of the system.",
            "The condenser is in contact with the hot reservoir of the refrigeration system.",
            "Part 3: Throttling or Expansion Valve: The liquid refrigerant is pushed through a throttling valve, which causes it to expand.",
            "When the refrigerant is forced through the throttle, its pressure is reduced, causing the liquid to expand.",
            "Part 4: Evaporation: The low pressure, low temperature refrigerant enters the evaporator, which is in contact with the cold reservoir.",
            "The refrigerant leaves the evaporator as a low temperature, low pressure gas and is taken into the compressor again, back at the beginning of the cycle.",
        ]
        expected = {
            ("component_operation", "compressor|compression", True),
            ("component_operation", "condenser|heat_rejection", True),
            ("component_operation", "expansion valve|pressure_reduction", True),
            ("component_operation", "evaporator|heat_absorption", True),
        }
        for publisher, passages in (
            ("BCcampus", live_bccampus),
            ("Chhatrapati Shahu Ji Maharaj University", live_csjmu),
        ):
            with self.subTest(publisher=publisher):
                self.assertTrue(
                    expected <= set(extract_page_component_evidence(self.request, passages)),
                    extract_page_component_evidence(self.request, passages),
                )
        collector = Collector(self.request, DAY)
        collector.page(BCAMPUS, "BCcampus", live_bccampus)
        collector.page(CSJMU_PDF, "Chhatrapati Shahu Ji Maharaj University", live_csjmu)
        self.assertTrue(collector.resolved(), {
            key: [(row["group"], row["passage"]) for row in rows]
            for key, rows in collector.rows.items()
        })

    def test_search_is_not_complete_after_only_one_component_is_verified(self):
        collector = Collector(self.request, DAY)
        collector.page(BCAMPUS, "BCcampus", [PAGE_A[3]])
        collector.page(CSJMU_PDF, "Chhatrapati Shahu Ji Maharaj University", [PAGE_B[1]])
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
        collector = Collector(self.request, DAY)
        collector.page(CSJMU_PDF, "Chhatrapati Shahu Ji Maharaj University", PAGE_B[4:])
        self.assertIn(
            (
                "component_sequence",
                "compressor>condenser>expansion valve>evaporator>compressor",
            ),
            collector.rows,
        )

    def test_approved_pdf_and_html_sources_share_publisher_policy(self):
        self.assertEqual(pdf_group(CSJMU_PDF), "Chhatrapati Shahu Ji Maharaj University")
        self.assertEqual(document_group(CSJMU_PDF), "Chhatrapati Shahu Ji Maharaj University")
        page_five = CSJMU_PDF.replace("#page=4", "#page=5")
        self.assertEqual(pdf_group(page_five), "Chhatrapati Shahu Ji Maharaj University")
        self.assertEqual(document_group(page_five), "Chhatrapati Shahu Ji Maharaj University")
        self.assertIsNone(pdf_group(CSJMU_PDF.replace("#page=4", "#zoom=150")))
        self.assertEqual(document_group(BCAMPUS), "BCcampus")
        self.assertIsNone(pdf_group("https://untrusted.example/manual.pdf"))
        with patch("eagle_teacher.provider.fetch_html", return_value="<p>BCcampus</p>") as fetch:
            read_document(BCAMPUS, timeout=2)
        self.assertEqual(
            fetch.call_args.kwargs["group_for"](BCAMPUS),
            "BCcampus",
        )

    def test_html_passages_preserve_order_between_paragraphs_and_list_items(self):
        from eagle_teacher.provider import passages

        html = (
            "<article>"
            "<p>A cyclic device consists of four pieces of equipment.</p>"
            "<ol>"
            "<li>An evaporator absorbs heat from the cooled space.</li>"
            "<li>A compressor raises refrigerant pressure.</li>"
            "<li>A condenser rejects heat to the surroundings.</li>"
            "<li>An expansion valve reduces refrigerant pressure.</li>"
            "</ol>"
            "<p>This paragraph follows the equipment list.</p>"
            "</article>"
        )
        extracted = passages(html)
        expected_order = [
            "A cyclic device consists of four pieces of equipment.",
            "An evaporator absorbs heat from the cooled space.",
            "A compressor raises refrigerant pressure.",
            "A condenser rejects heat to the surroundings.",
            "An expansion valve reduces refrigerant pressure.",
            "This paragraph follows the equipment list.",
        ]
        self.assertEqual(extracted, expected_order)
        self.assertIn(
            (
                "component_sequence",
                "compressor>condenser>expansion valve>evaporator>compressor",
                True,
            ),
            extract_cycle_sequence(self.request, " ".join(extracted)),
        )

    def test_pdf_reader_rejoins_wrapped_lines_without_crossing_page_breaks(self):
        from eagle_teacher.provider import passages

        pdf_text = (
            "EVAPORATOR: In the evaporator the refrigerant absorbs the heat\n"
            "from the object to be cooled.\n\n"
            "COMPRESSOR: The vapour refrigerant is compressed at a very high pressure."
        )
        with patch(
            "eagle_teacher.document_provider.download_pdf",
            return_value={"status": "read", "text": pdf_text},
        ):
            document = read_document(CSJMU_PDF, timeout=2)
        extracted = passages(document)
        self.assertTrue(
            any("absorbs the heat from the object to be cooled" in p for p in extracted),
            extracted,
        )
        self.assertTrue(
            any("refrigerant is compressed at a very high pressure" in p for p in extracted),
            extracted,
        )

    def test_search_discovery_uses_document_policy_including_pdfs(self):
        with patch("eagle_derin_arastirma.search_web", return_value=[]) as search:
            open_research.existing_search("vapor compression refrigeration cycle", "en-US")
        policy = search.call_args.kwargs["url_policy"]
        self.assertEqual(policy(CSJMU_PDF), "Chhatrapati Shahu Ji Maharaj University")
        self.assertEqual(policy(BCAMPUS), "BCcampus")
        self.assertIsNone(policy("https://untrusted.example/manual.pdf"))
        with patch("eagle_derin_arastirma.search_web", return_value=[]) as general_search:
            open_research.existing_search("Example Pump how it works", "en-US")
        self.assertIsNone(general_search.call_args.kwargs["url_policy"](CSJMU_PDF))
        self.assertEqual(
            general_search.call_args.kwargs["url_policy"](BCAMPUS),
            "BCcampus",
        )

    def test_two_publishers_must_support_all_four_roles_and_cycle_order(self):
        clipped_bccampus = list(PAGE_A)
        clipped_bccampus[4] = (
            "A condenser, through which heat is rejected to a heat source (e.g."
        )
        pages = {BCAMPUS: clipped_bccampus, CSJMU_PDF: PAGE_B}

        def search(_query, _locale):
            return [{"url": BCAMPUS}, {"url": CSJMU_PDF}]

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
            {"BCcampus", "Chhatrapati Shahu Ji Maharaj University"},
        )
        self.assertIn("Kompresör:", result["answer"])
        self.assertIn("Kondenser:", result["answer"])
        self.assertIn("Genleşme vanası:", result["answer"])
        self.assertIn("Evaporatör:", result["answer"])
        self.assertIn("kompresöre geri döner", result["answer"])


if __name__ == "__main__":
    unittest.main()
