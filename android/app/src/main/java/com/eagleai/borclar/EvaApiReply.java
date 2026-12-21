package com.eagleai.borclar;

import java.io.IOException;

/** A useful server reply is different from a successful fact verification. */
final class EvaApiReply {
    private EvaApiReply() {}

    static String message(int status, String answer, String error) throws IOException {
        if (status < 200 || status >= 300) throw new IOException("HTTP " + status);
        String reply = answer == null ? "" : answer.trim();
        if (!reply.isEmpty()) return reply;
        reply = error == null ? "" : error.trim();
        if (!reply.isEmpty()) return reply;
        throw new IOException("API yanıtında okunabilir mesaj yok");
    }
}
