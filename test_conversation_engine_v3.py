import unittest
from eagle_conversation_engine import build_state
from eagle_akil_motoru import EagleAkilMotoru

class ConversationTests(unittest.TestCase):
    def test_isolation(self):
        motor = EagleAkilMotoru(lambda message, history: {
            "intent": "spor" if message == "Maç" else "sohbet",
            "arac": "spor_kaynaklari" if message == "Maç" else "eagle_sohbet"})
        motor.planla("Maç", [])
        result = motor.planla("Peki", [])
        self.assertEqual(result["karar"]["intent"], "sohbet")
        self.assertFalse(result["karar"]["baglam_kullanildi"])

    def test_clarification(self):
        history = [{"role":"user","text":"Orb lar hakkında bilgi ver"},
                   {"role":"assistant","text":"Hangi anlamını araştırmamı istersin?"}]
        state = build_state("Bilinmeyen cisimler", history)
        self.assertTrue(state.inherited)
        self.assertTrue(state.pending_clarification)
        self.assertIn("Bilinmeyen cisimler", state.resolved)
        self.assertFalse(build_state("Fotosentez nedir?", history).inherited)

    def test_option_resolution(self):
        history = [{"role":"user","text":"Orb hakkında bilgi ver"},
                   {"role":"model","text":"Hangi anlamını araştırmamı istersin?\n• Globus cruciger\n• Orb-weaver spider\n• The Orb\n• Ultraman Orb"}]
        for message, expected in [("ikincisi","Orb-weaver spider"), ("ultraman olanı","Ultraman Orb")]:
            with self.subTest(message=message):
                state = build_state(message, history)
                self.assertTrue(state.inherited)
                self.assertEqual(state.resolved, expected + " hakkında bilgi ver")
        self.assertFalse(build_state("Fotosentez nedir?", history).inherited)

    def test_independent_requests_after_clarification(self):
        for role in ("model", "assistant"):
            history = [{"role":"user","text":"Orb hakkında bilgi ver"},
                       {"role":role,"text":"Hangi anlamını araştırmamı istersin?"}]
            for message in ("bugün tarih ne", "100 dolar kaç TL", "yarın hangi gün", "Fotosentez nedir"):
                with self.subTest(role=role, message=message):
                    state = build_state(message, history)
                    self.assertFalse(state.inherited)
                    self.assertEqual(state.resolved, message)

    def test_no_history(self):
        state = build_state("Araştırma", [])
        self.assertFalse(state.inherited)
        self.assertEqual(state.previous_user, "")
        self.assertFalse(state.pending_clarification)

if __name__ == "__main__":
    unittest.main()
