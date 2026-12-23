import unittest
from unittest.mock import patch
from urllib.error import HTTPError, URLError
from eagle_teacher.provider import fetch_html


class FetchDiagnosticsTest(unittest.TestCase):
    url = "https://www.usgs.gov/test"

    def check_error(self, error, expected):
        report = {}
        with patch("eagle_teacher.provider.build_opener") as opener:
            opener.return_value.open.side_effect = error
            result = fetch_html(
                self.url,
                group_for=lambda u: "test",
                diagnostic=report
            )
        self.assertEqual(result, "")
        self.assertEqual(report.get("fetch_reason"), expected)

    def test_http_errors(self):
        for code, expected in [
            (404, "not_found"),
            (410, "not_found"),
            (403, "access_denied"),
            (401, "access_denied"),
            (429, "rate_limited"),
            (503, "server_error"),
            (500, "server_error"),
            (400, "http_error")
        ]:
            with self.subTest(code=code):
                self.check_error(
                    HTTPError(self.url, code, "test", {}, None),
                    expected
                )

    def test_timeout(self):
        self.check_error(TimeoutError(), "timeout")

    def test_wrapped_timeout(self):
        self.check_error(
            URLError(TimeoutError()), "timeout"
        )

    def test_network_error(self):
        self.check_error(
            URLError("offline"), "network_error"
        )

    def test_policy_rejection(self):
        report = {}
        with patch("eagle_teacher.provider.build_opener") as opener:
            result = fetch_html(
                self.url,
                group_for=lambda u: None,
                diagnostic=report
            )
            opener.assert_not_called()
        self.assertEqual(result, "")
        self.assertEqual(
            report["fetch_reason"], "policy_rejected"
        )
