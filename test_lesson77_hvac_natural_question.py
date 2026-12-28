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
    def test_singular_and_plural_component_questions_become_mechanism_requests(self):
        for question in HVAC_QUESTIONS:
            with self.subTest(question=question):
                request = open_research.parse_natural_research(question)

                self.assertIsNotNone(request)
                self.assertEqual(request.kind, "mechanism")
                self.assertEqual(request.subject, "klima")
                self.assertEqual(request.alternate_label, "air conditioner")

                queries = open_research.plan(request)
                self.assertEqual(queries[0], ("klima nasıl çalışır", "tr-TR"))
                self.assertEqual(queries[1], ("air conditioner how it works", "en-US"))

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
