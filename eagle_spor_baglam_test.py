import unittest
from eagle_api import eagle_genel_baglam_coz


class SporBaglamTest(unittest.TestCase):

    def test_baglam(self):
        gecmis = [
            {"role": "user",
             "text": "AEK GS ilk yarı sonucu"},
            {"role": "assistant",
             "text": "İlk yarı 1-1"}
        ]

        testler = [
            ("Peki ikinci yarı?",
             "aek gs ikinci yarı sonucu"),
            ("Kaç kaç bitti?",
             "aek gs maç skoru"),
            ("İlk yarı?",
             "aek gs ilk yarı sonucu"),
            ("Liverpool Arsenal ilk yarı sonucu",
             "Liverpool Arsenal ilk yarı sonucu"),
            ("Adana hava durumu",
             "Adana hava durumu"),
            ("Python kodu yaz",
             "Python kodu yaz"),
            ("Real Madrid Barcelona kaç kaç",
             "Real Madrid Barcelona kaç kaç"),
            ("Fenerbahçe Beşiktaş kaç kaç",
             "Fenerbahçe Beşiktaş kaç kaç"),
            ("Bayern Münih Dortmund kaç kaç",
             "Bayern Münih Dortmund kaç kaç"),
        ]

        for soru, beklenen in testler:
            with self.subTest(soru=soru):
                self.assertEqual(
                    eagle_genel_baglam_coz(
                        soru, gecmis
                    ),
                    beklenen
                )
                print("PASS:", soru)


if __name__ == "__main__":
    unittest.main(verbosity=2)
