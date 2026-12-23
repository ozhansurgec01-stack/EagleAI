import unittest
from collections import Counter
from eagle_teacher.economic_research import (
    collect, extract, INDICATORS
)

CODE = "NY.GDP.MKTP.CD"

def row(country="COL", code=CODE,
        year="2025", value=100):
    return {
        "countryiso3code": country,
        "indicator": {"id": code},
        "date": year,
        "value": value
    }

class Lesson71(unittest.TestCase):

    def test_latest(self):
        self.assertEqual(
            extract([{}, [
                row(year="2023", value=50),
                row(year="2025", value=100)
            ]], "COL", CODE),
            (2025, 100)
        )

    def test_wrong_country(self):
        self.assertIsNone(
            extract([{}, [row(country="JPN")]],
                    "COL", CODE)
        )

    def test_wrong_indicator(self):
        self.assertIsNone(
            extract([{}, [row(code="WRONG")]],
                    "COL", CODE)
        )

    def test_invalid_values(self):
        for value in [
            None, True, "100",
            float("nan"), float("inf")
        ]:
            with self.subTest(value=value):
                self.assertIsNone(
                    extract([{}, [row(value=value)]],
                            "COL", CODE)
                )

    def test_future_data(self):
        self.assertIsNone(
            extract([{}, [row(year="2099")]],
                    "COL", CODE)
        )

    def test_invalid_payload(self):
        for payload in [None, {}, [], [1, {}]]:
            self.assertIsNone(
                extract(payload, "COL", CODE)
            )

    def test_retry(self):
        calls = Counter()

        def provider(url):
            code = url.split("/indicator/")[1].split("?")[0]
            calls[code] += 1
            if calls[code] == 1:
                raise TimeoutError()
            return [{}, [row(code=code)]]

        result = collect("COL", provider)
        self.assertEqual(len(result["records"]), 5)
        self.assertEqual(result["missing"], [])
        self.assertEqual(sum(calls.values()), 10)

    def test_partial_failure(self):
        def provider(url):
            code = url.split("/indicator/")[1].split("?")[0]
            if code == CODE:
                raise TimeoutError()
            return [{}, [row(code=code)]]

        result = collect("COL", provider)
        self.assertEqual(len(result["records"]), 4)
        self.assertEqual(result["missing"], [CODE])

    def test_total_failure(self):
        def provider(url):
            raise TimeoutError()

        result = collect("COL", provider)
        self.assertEqual(result["records"], [])
        self.assertEqual(len(result["missing"]), 5)

    def test_no_false_verification(self):
        def provider(url):
            code = url.split("/indicator/")[1].split("?")[0]
            return [{}, [row(code=code)]]

        result = collect("COL", provider)
        self.assertEqual(len(result["records"]), 5)
        for record in result["records"]:
            self.assertFalse(
                record["independently_verified"]
            )

    def test_invalid_country(self):
        def provider(url):
            self.fail("Invalid country triggered request")

        result = collect("../COL", provider)
        self.assertEqual(result["records"], [])

if __name__ == "__main__":
    unittest.main()
