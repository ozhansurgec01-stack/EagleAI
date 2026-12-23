import unittest
from eagle_teacher.open_research import Request
from eagle_teacher.causal_research import extract
from eagle_teacher.research_strategy import (
    blocked_groups, access_feedback, audit
)


class Lesson72Test(unittest.TestCase):

    def test_generalized_occurrence(self):
        cases=[
            ("glaciers","melt","Glaciers are melting.",True),
            ("glaciers","melt","Glaciers have melted.",True),
            ("rivers","freeze","Rivers have frozen.",True),
            ("trees","grow","Trees are growing.",True),
            ("lakes","shrink","Lakes have shrunk.",True),
            ("species","disappear","Species have disappeared.",True),
            ("conditions","change","Conditions are changing.",True),
            ("rivers","freeze","Rivers were freezing.",True),
            ("trees","grow","Trees are not growing.",None),
            ("lakes","shrink","Lakes might have shrunk.",None),
            ("rivers","freeze","Rivers may not freeze.",None),
            ("rivers","freeze","Rivers cannot freeze.",False),
            ("trees","grow","If trees grow, forests expand.",None),
            ("lakes","shrink","Oceans have shrunk.",None),
            ("species","disappear","Have species disappeared?",None),
            ("conditions","change","Conditions are changing according to rumors.",None)
        ]

        for subject,verb,sentence,expected in cases:
            with self.subTest(sentence=sentence):
                rows=extract(
                    Request("possibility",subject,verb),
                    sentence
                )
                self.assertIs(
                    rows[0][2] if rows else None,
                    expected
                )

    def test_access_strategy(self):
        report={"attempts":[
            {"publisher":"A","status":"unavailable",
             "fetch_reason":"access_denied"},
            {"publisher":"B","status":"unavailable",
             "fetch_reason":"rate_limited"},
            {"publisher":"C","status":"unavailable",
             "fetch_reason":"not_found"},
            {"publisher":"D","status":"unavailable",
             "fetch_reason":"timeout"},
            {"publisher":"E","status":"causal_evidence"}
        ]}

        self.assertEqual(blocked_groups(report),{"A","B"})
        self.assertEqual(access_feedback(report),{
            "access_denied":1,
            "rate_limited":1,
            "not_found":1,
            "timeout":1
        })

        audit(report)
        self.assertEqual(
            report["strategy_feedback"]["scope"],
            "current_research_only"
        )

    def test_no_permanent_ban(self):
        self.assertEqual(blocked_groups({}),set())
