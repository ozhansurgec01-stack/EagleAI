import unittest
from urllib.error import HTTPError
from eagle_wiki_http import open_wiki

class RetryTests(unittest.TestCase):
    def test_retry_after(self):
        calls, waits = [], []
        def opener(req,timeout):
            calls.append(req)
            if len(calls)==1:
                raise HTTPError("https://example.org",429,"limit",{"Retry-After":"90"},None)
            return "ok"
        self.assertEqual(open_wiki("test",opener=opener,sleep=waits.append),"ok")
        self.assertEqual(waits,[90])

    def test_bounded(self):
        waits=[]
        def opener(req,timeout):
            raise HTTPError("https://example.org",429,"limit",{},None)
        with self.assertRaises(HTTPError):
            open_wiki("test",opener=opener,sleep=waits.append)
        self.assertEqual(waits,[60,120])
