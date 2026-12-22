package com.eagleai.borclar;

public final class EvaSpeechTextTest {
    private static void eq(String expected, String actual) {
        if (!expected.equals(actual)) throw new AssertionError(actual);
    }
    public static void main(String[] args) {
        eq("Plüton, bir cüce gezegendir ve 5 uydusu vardır. Bağımsız doğrulayamadım.",
            EvaSpeechText.duzenle("Plüton, bir cüce gezegendir ve 5 uydusu vardır. [1, 2]\n\nBağımsız doğrulayamadım.", true));
        eq("Kaynakta “moving liquid”", EvaSpeechText.duzenle("Kaynakta “moving liquid” [3]", true));
        eq("Dizi: [1, 2]", EvaSpeechText.duzenle("Dizi: [1, 2]"));
        eq("5 uydusu vardır.", EvaSpeechText.duzenle("5 uydusu vardır. [1]", true));
        eq("bir iki", EvaSpeechText.duzenle("1-2"));
        eq("100 Türk lirası", EvaSpeechText.duzenle("100 TL"));
    }
}
