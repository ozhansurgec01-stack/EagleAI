import unittest
import random
from unittest.mock import patch
from eagle_teacher.lesson30 import local_response
from eagle_teacher.quantity_reasoning import answer_quantity


class QuantityExam(unittest.TestCase):

    def test_unseen_problems(self):
        rng = random.Random(7712)

        for i in range(150):
            initial = rng.randint(500, 2000)
            incoming = rng.randint(1, 40)
            outgoing = rng.randint(1, 40)
            duration = rng.randint(1, 10)

            place, unit, item = rng.choice([
                ("depoda", "litre", "su"),
                ("ambarda", "kilogram", "tahil"),
                ("kutuda", "adet", "urun"),
                ("siloda", "kg", "yem")
            ])

            rate, time = rng.choice([
                ("dakikada", "dakika"),
                ("saatte", "saat"),
                ("gunde", "gun")
            ])

            q = (
                f"Bir {place} {initial} {unit} {item} var. "
                f"{rate} {incoming} {unit} {item} giriyor "
                f"ve {outgoing} {unit} {item} cikiyor. "
                f"{duration} {time} sonra {place} "
                f"kac {unit} {item} olur?"
            )

            expected = initial + (
                incoming - outgoing
            ) * duration

            with self.subTest(i=i, question=q):
                z = local_response(q)
                self.assertIsNotNone(z)
                self.assertEqual(
                    z.get("calculation_value"), expected
                )
                self.assertFalse(z["web_search"])
                self.assertEqual(z["research_sources"], [])

    def test_original_failure(self):
        q = (
            "Bir depoda 120 litre su var. "
            "Dakikada 8 litre su giriyor, "
            "3 litre su çıkıyor. "
            "10 dakika sonra depoda kaç litre "
            "su olur? Neden?"
        )

        with patch(
            "eagle_teacher.integration.make_provider",
            side_effect=AssertionError("Unexpected web")
        ):
            z = local_response(q)

        self.assertIsNotNone(z)
        self.assertEqual(z.get("calculation_value"), 170)
        self.assertFalse(z["web_search"])

    def test_direction(self):
        for a, b, expected in [
            (17, 9, "artar"),
            (4, 19, "azalır"),
            (13, 13, "değişmez")
        ]:
            q = (
                f"Bir depoya dakikada {a} litre su "
                f"giriyor ve {b} litre su çıkıyor. "
                "Su miktarı artar mı, azalır mı?"
            )

            with self.subTest(a=a, b=b):
                z = local_response(q)
                self.assertIsNotNone(z)
                self.assertIn(expected, z["answer"])
                self.assertFalse(z["web_search"])

    def test_depletion(self):
        q = (
            "Bir depoda 10 litre su var. "
            "Dakikada 2 litre su giriyor ve "
            "7 litre su çıkıyor. "
            "10 dakika sonra depoda kaç litre su kalır?"
        )

        z = answer_quantity(q)
        self.assertIsNotNone(z)
        self.assertEqual(z["calculation_status"], "clarify")
        self.assertNotIn("calculation_value", z)

    def test_unrelated_questions(self):
        for q in [
            "Bugün çok yoruldum.",
            "Dünya neden dönüyor?",
            "120 + (8 - 3) × 10 kaç eder?",
            "Bana bir hikaye anlat."
        ]:
            self.assertIsNone(answer_quantity(q))


if __name__ == "__main__":
    unittest.main()
