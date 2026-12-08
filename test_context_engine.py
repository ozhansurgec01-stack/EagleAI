import unittest
from datetime import datetime, timezone, timedelta
from eagle_context_engine import resolve, match_status

class ContextTests(unittest.TestCase):
    def test_chain(self):
        h = [{"role":"user","text":"Kanada hakkında bilgi ver"},
             {"role":"user","text":"Nüfusu ne kadar?"}]
        self.assertEqual(resolve("Başkentı nedir?", h).topic, "Kanada")
    def test_new_topic(self):
        h = [{"role":"user","text":"Kanada hakkında bilgi ver"}]
        self.assertFalse(resolve("Japonya hakkında bilgi ver", h).inherited)
    def test_empty(self):
        self.assertFalse(resolve("Nüfusu ne kadar?", []).inherited)
    def test_clock_followup(self):
        h = [{"role":"user","text":"AEK GS maçı kaç kaç devam ediyor"}]
        self.assertEqual(resolve("Kaçıncı dakika şu anda oynanıyor", h).resolved,
                         "aek gs maç kaçıncı dakika")
    def test_status(self):
        m = {"ev":"A","deplasman":"B"}
        for state, expected in [("post","sona erdi"),("pre","başlamadı"),("in","67")]:
            c = {"date":datetime.now(timezone.utc).isoformat(),
                 "status":{"type":{"state":state},"displayClock":"67'"}}
            self.assertIn(expected, match_status({"header":{"competitions":[c]}},m))
    def test_stoppage_clock(self):
        for clock in ("90'+10'", "45'+3'", "90+5", "67'", "67"):
            c = {"date":datetime.now(timezone.utc).isoformat(),
                 "status":{"type":{"state":"in"},"displayClock":clock}}
            result = match_status({"header":{"competitions":[c]}},
                                  {"ev":"A","deplasman":"B"})
            self.assertIn("Maç dakikası: " + clock, result)
            self.assertEqual(len(result.splitlines()), 3)
    def test_stale(self):
        c = {"date":(datetime.now(timezone.utc)-timedelta(days=1)).isoformat(),
             "status":{"type":{"state":"in"},"displayClock":"67'"}}
        self.assertIn("doğrulanamadı",match_status({"header":{"competitions":[c]}},{"ev":"A","deplasman":"B"}))

if __name__ == "__main__":
    unittest.main()
