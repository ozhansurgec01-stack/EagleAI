import unittest
from unittest.mock import patch

from eagle_teacher import open_research
from eagle_teacher.integration import maybe_answer

DAY = "2026-12-28"
HVAC_QUESTIONS = (
    (
        "Bir klima soğutma çevrimini nasıl gerçekleştirir? "
        "Kompresör, kondenser, genleşme vanası ve evaporatörün "
        "görevlerini ve birbirleriyle ilişkilerini açıkla."
    ),
    (
        "Bir klima soğutma çevrimini nasıl gerçekleştirir? "
        "Kompresör, kondenser, genleşme vanası ve evaporatörün "
        "görevlerini ve birbirleriyle ilişkisini açıkla."
    ),
)


class HvacNaturalQuestionTests(unittest.TestCase):
    def test_curated_source_seeds_are_narrowly_scoped_and_contain_only_urls(self):
        request = open_research.parse_natural_research(HVAC_QUESTIONS[1])
        self.assertEqual(
            open_research.component_source_seeds(request),
            (
                "https://archive.nptel.ac.in/content/storage2/courses/112106133/"
                "Module_6/6_Simple_Vapor_Compression_RS.pdf#page=1",
                "https://energyeducation.ca/encyclopedia/Air_conditioner",
                "https://energyeducation.ca/encyclopedia/Heat_pump",
            ),
        )
        generic = type(
            "GenericRequest",
            (),
            {
                "kind": "mechanism",
                "components": (),
                "discovery_topic": "pump mechanism",
            },
        )()
        self.assertEqual(open_research.component_source_seeds(generic), ())

    def test_singular_and_plural_component_questions_become_mechanism_requests(self):
        for question in HVAC_QUESTIONS:
            with self.subTest(question=question):
                request = open_research.parse_natural_research(question)

                self.assertIsNotNone(request)
                self.assertEqual(request.kind, "mechanism")
                self.assertEqual(request.subject, "klima")
                self.assertEqual(request.alternate_label, "air conditioner")
                self.assertEqual(
                    request.discovery_topic,
                    "vapor compression refrigeration cycle",
                )
                self.assertEqual(
                    {name for name, _ in request.components},
                    {"compressor", "condenser", "expansion valve", "evaporator"},
                )

                queries = open_research.plan(request)
                self.assertEqual(len(queries), 4)
                self.assertEqual(queries[0][1], "tr-TR")
                self.assertIn("genleşme vanası", queries[0][0])
                self.assertIn("compressor condenser expansion valve evaporator", queries[1][0])
                self.assertIn("site:archive.nptel.ac.in", queries[2][0])
                self.assertIn("site:energyeducation.ca", queries[3][0])

    def test_component_adapter_does_not_capture_unrelated_subjects(self):
        question = (
            "Bir buzdolabı soğutma çevrimini nasıl gerçekleştirir? "
            "Kompresör, kondenser, genleşme vanası ve evaporatörün "
            "görevlerini ve birbirleriyle ilişkisini açıkla."
        )
        self.assertIsNone(open_research.parse_natural_research(question))

    def test_existing_short_mechanism_questions_stay_supported(self):
        for question, expected in (
            ("Klima nasıl çalışır?", "klima"),
            ("Isı pompası nasıl çalışır?", "isi pompasi"),
        ):
            with self.subTest(question=question):
                request = open_research.parse_natural_research(question)
                self.assertIsNotNone(request)
                self.assertEqual(request.kind, "mechanism")
                self.assertEqual(request.subject, expected)

    def test_both_long_question_forms_reach_existing_research_runner(self):
        for question in HVAC_QUESTIONS:
            with self.subTest(question=question):
                with patch(
                    "eagle_teacher.open_research.run",
                    return_value={"ok": True, "answer": "runner-called"},
                ) as runner:
                    result = maybe_answer(
                        question,
                        mode="serve",
                        web_enabled=True,
                        as_of=DAY,
                    )

                self.assertEqual(result["answer"], "runner-called")
                self.assertEqual(runner.call_count, 1)
                request = runner.call_args.args[0]
                self.assertEqual(request.kind, "mechanism")
                self.assertEqual(request.alternate_label, "air conditioner")
                self.assertTrue(runner.call_args.kwargs["web_enabled"])


if __name__ == "__main__":
    unittest.main()
