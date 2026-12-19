"""Debt mutation regressions, isolated from production JSON data."""
import concurrent.futures
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import borc_modulu as debts


class DebtSafetyTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "debts.json"
        self.override = patch.object(debts, "BORC_DOSYASI", self.path)
        self.override.start()
        self.addCleanup(self.override.stop)
        self.debt = debts.borc_ekle("Elektrik", "Fatura", 100)

    def test_invalid_amounts_leave_file_unchanged(self):
        before = self.path.read_bytes()
        for amount in (-5, 0, float("nan"), float("inf"), True, "invalid", None):
            with self.subTest(amount=amount):
                with self.assertRaises(ValueError):
                    debts.odeme_yap(self.debt["id"], amount)
                with self.assertRaises(ValueError):
                    debts.borc_ekle("Test", "Genel", amount)
                self.assertEqual(self.path.read_bytes(), before)

    def test_invalid_update_leaves_file_unchanged(self):
        before = self.path.read_bytes()
        for kwargs in ({"toplam_borc": -1}, {"toplam_borc": float("nan")},
                       {"odenen_tutar": -1}, {"odenen_tutar": float("inf")}):
            with self.assertRaises(ValueError):
                debts.borc_guncelle(self.debt["id"], **kwargs)
            self.assertEqual(self.path.read_bytes(), before)

    def test_legacy_ids_preserved_and_never_reused(self):
        self.path.write_text(json.dumps({"borclar": [
            dict(self.debt, id="1"), dict(self.debt, id="2", ad="Su")
        ]}))
        debts.borc_sil("1")
        added = debts.borc_ekle("Kredi", "Kredi", 200)
        self.assertNotIn(added["id"], ("1", "2"))
        self.assertEqual(debts.borclari_yukle()[0]["id"], "2")
        debts.borc_sil(added["id"])
        self.assertNotEqual(debts.borc_ekle("Yeni", "Genel", 1)["id"], added["id"])

    def test_replay_same_key_is_exactly_once(self):
        first = debts.odeme_yap(self.debt["id"], 10, "payment-1")
        second = debts.odeme_yap(self.debt["id"], 10, "payment-1")
        self.assertEqual(first, second)
        self.assertEqual(debts.borclari_yukle()[0]["kalan_borc"], 90)
        with self.assertRaises(debts.OdemeAnahtariCakismasi):
            debts.odeme_yap(self.debt["id"], 20, "payment-1")
        debts.odeme_yap(self.debt["id"], 10, "payment-2")
        self.assertEqual(debts.borclari_yukle()[0]["kalan_borc"], 80)

    def test_replay_after_delete_does_not_touch_new_record(self):
        first = debts.odeme_yap(self.debt["id"], 10, "paid")
        debts.borc_sil(self.debt["id"])
        debts.borc_ekle("Elektrik", "Fatura", 100)
        self.assertEqual(debts.odeme_yap(self.debt["id"], 10, "paid"), first)
        self.assertEqual(debts.borclari_yukle()[0]["kalan_borc"], 100)

    def test_legacy_calls_still_work_and_distinct_payments_are_allowed(self):
        self.assertTrue(debts.odeme_yap("Elektrik", 10)[0])
        self.assertTrue(debts.odeme_yap("Elektrik", 10)[0])
        self.assertEqual(debts.borclari_yukle()[0]["kalan_borc"], 80)

    def test_overpayment_and_decimal_exactness(self):
        with self.assertRaises(ValueError):
            debts.odeme_yap(self.debt["id"], 101)
        small = debts.borc_ekle("Küçük", "Genel", 0.3)
        debts.odeme_yap(small["id"], 0.1)
        _, done = debts.odeme_yap(small["id"], 0.2)
        self.assertEqual(done["kalan_borc"], 0)

    def test_concurrent_retries(self):
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(lambda _: debts.odeme_yap(
                self.debt["id"], 10, "same"), range(16)))
        self.assertTrue(all(result[0] for result in results))
        self.assertEqual(debts.borclari_yukle()[0]["kalan_borc"], 90)

    def test_concurrent_distinct_payments(self):
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            list(pool.map(lambda i: debts.odeme_yap(
                self.debt["id"], 1, str(i)), range(20)))
        self.assertEqual(debts.borclari_yukle()[0]["kalan_borc"], 80)

    def test_concurrent_process_payments(self):
        code = (
            "import sys; from pathlib import Path; import borc_modulu as b; "
            "b.BORC_DOSYASI = Path(sys.argv[1]); "
            "assert b.odeme_yap(sys.argv[2], 1, sys.argv[3])[0]"
        )
        processes = [subprocess.Popen(
            [sys.executable, "-c", code, str(self.path), self.debt["id"], f"proc-{i}"]
        ) for i in range(8)]
        self.assertTrue(all(p.wait(timeout=10) == 0 for p in processes))
        self.assertEqual(debts.borclari_yukle()[0]["kalan_borc"], 92)

    def test_write_failure_not_reported_as_success(self):
        before = self.path.read_bytes()
        with patch.object(debts.os, "replace", side_effect=OSError("disk error")):
            with self.assertRaises(OSError):
                debts.odeme_yap(self.debt["id"], 10, "payment-1")
        self.assertEqual(self.path.read_bytes(), before)
        self.assertTrue(debts.odeme_yap(self.debt["id"], 10, "payment-1")[0])

    def test_corrupt_data_is_not_overwritten(self):
        self.path.write_text("{broken")
        with self.assertRaises(ValueError):
            debts.borc_ekle("Yeni", "Genel", 10)
        self.assertEqual(self.path.read_text(), "{broken")

    def test_natural_language_negative_payment_and_thousands(self):
        before = self.path.read_bytes()
        self.assertIn("büyük", debts.borc_mesaji_isle("Elektrik -10 TL ödedim"))
        self.assertEqual(before, self.path.read_bytes())
        self.assertEqual(debts.para_degerini_oku("2.318"), 2318)
        self.assertEqual(debts.para_degerini_oku("2.318,50"), 2318.5)

    def test_payment_api_status_and_replay(self):
        from eagle_api import app
        with app.test_client() as client:
            body = {"kisi": self.debt["id"], "tutar": 10}
            headers = {"Idempotency-Key": "api-1"}
            first = client.post("/api/odeme-yap", json=body, headers=headers)
            second = client.post("/api/odeme-yap", json=body, headers=headers)
            self.assertEqual(first.status_code, 200)
            self.assertEqual(first.get_json(), second.get_json())
            self.assertEqual(client.post("/api/odeme-yap", json=dict(body, tutar=20),
                                         headers=headers).status_code, 409)
            self.assertEqual(client.post("/api/odeme-yap", json=dict(body, tutar=-5)).status_code, 400)
            self.assertEqual(debts.borclari_yukle()[0]["kalan_borc"], 90)


if __name__ == "__main__":
    unittest.main()
