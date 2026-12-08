import unittest
from eagle_spor_niyeti import spor_niyeti_coz
from eagle_spor_bolum import espn_bolum_coz


def veri():
    return {
        "header": {
            "competitions": [{
                "status": {
                    "type": {
                        "name": "STATUS_FULL_TIME",
                        "completed": True,
                        "state": "post"
                    }
                },
                "competitors": [
                    {
                        "homeAway": "home",
                        "team": {"displayName": "Takim A"},
                        "score": "3",
                        "linescores": [
                            {"displayValue": "1"},
                            {"displayValue": "2"}
                        ]
                    },
                    {
                        "homeAway": "away",
                        "team": {"displayName": "Takim B"},
                        "score": "2",
                        "linescores": [
                            {"displayValue": "1"},
                            {"displayValue": "1"}
                        ]
                    }
                ]
            }]
        }
    }


class SporV3Test(unittest.TestCase):

    def test_ilk_yari_niyeti(self):
        n = spor_niyeti_coz("AEK GS ilk yarı sonucu")
        self.assertEqual(n.bolum, "ilk_yari")
        self.assertEqual(n.sorgu, "skor")

    def test_ikinci_yari_niyeti(self):
        n = spor_niyeti_coz(
            "Liverpool Arsenal ikinci yarı sonucu"
        )
        self.assertEqual(n.bolum, "ikinci_yari")

    def test_sinav(self):
        self.assertFalse(
            spor_niyeti_coz("Sınav sonucu").aktif
        )

    def test_elektronik(self):
        self.assertFalse(
            spor_niyeti_coz("Elektronik devre").aktif
        )

    def test_yilin_yarisi(self):
        self.assertFalse(
            spor_niyeti_coz("Yılın ilk yarısı").aktif
        )

    def test_ilk_yari_skoru(self):
        r = espn_bolum_coz(veri(), "ilk_yari")
        self.assertEqual(
            [t["skor"] for t in r["takimlar"]],
            [1, 1]
        )
        self.assertTrue(r["kesin"])

    def test_ikinci_yari_skoru(self):
        r = espn_bolum_coz(veri(), "ikinci_yari")
        self.assertEqual(
            [t["skor"] for t in r["takimlar"]],
            [2, 1]
        )

    def test_eksik_veri(self):
        self.assertIsNone(
            espn_bolum_coz({}, "ilk_yari")
        )

    def test_tutarsiz_skor(self):
        d = veri()
        d["header"]["competitions"][0][
            "competitors"
        ][0]["score"] = "9"

        self.assertIsNone(
            espn_bolum_coz(d, "ilk_yari")
        )

    def test_baslamamis_mac(self):
        d = veri()
        d["header"]["competitions"][0]["status"] = {
            "type": {
                "name": "STATUS_SCHEDULED",
                "state": "pre",
                "completed": False
            }
        }

        self.assertIsNone(
            espn_bolum_coz(d, "ilk_yari")
        )

    def test_eksik_bolum(self):
        d = veri()
        d["header"]["competitions"][0][
            "competitors"
        ][0]["linescores"] = []

        self.assertIsNone(
            espn_bolum_coz(d, "ilk_yari")
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
