package com.eagleai.borclar;

import java.io.IOException;

public final class EvaApiReplyTest {
    private static void expect(String want, String got) {
        if (!want.equals(got)) throw new AssertionError("Expected " + want + ", got " + got);
    }
    private static void reject(int status, String answer, String error) throws Exception {
        try {
            EvaApiReply.message(status, answer, error);
            throw new AssertionError("Accepted invalid response");
        } catch (IOException expected) {}
    }
    public static void main(String[] args) throws Exception {
        expect("206 kemik", EvaApiReply.message(200, " 206 kemik ", null));
        expect("Araştırma tamamlanamadı", EvaApiReply.message(200, "Araştırma tamamlanamadı", "Araştırma tamamlanamadı"));
        expect("Kaynak bulunamadı", EvaApiReply.message(200, " ", "Kaynak bulunamadı"));
        expect("Sonuç: 184", EvaApiReply.message(201, "Sonuç: 184", null));
        reject(200, null, null);
        reject(200, " ", " ");
        reject(503, "Bir hata", "sunucu kapalı");
        System.out.println("EVA reply contract: 7/7");
    }
}
