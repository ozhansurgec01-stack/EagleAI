package com.eagleai.borclar;

import java.util.Locale;
import java.util.regex.Pattern;
import java.util.regex.Matcher;

public final class EvaSpeechText {

    private static final String[] SAYILAR = {
        "sıfır","bir","iki","üç","dört",
        "beş","altı","yedi","sekiz","dokuz"
    };

    private static final Pattern SKOR = Pattern.compile(
        "(?<![\\d./-])([0-9])\\s*[-–−]\\s*([0-9])(?![\\d./-])"
        + "(?!\\s*(?:gün|hafta|ay|yıl|saat|dakika|metre|kg|adet|TL)\\b)",
        Pattern.CASE_INSENSITIVE | Pattern.UNICODE_CASE
    );

    public static String duzenle(String text) {
        return duzenle(text, false);
    }

    public static String duzenle(String text, boolean auditedResearch) {

        if(text == null) return "";

        if(text.contains("TAKIM|")) {
            StringBuilder tablo = new StringBuilder();

            for(String satir : text.split("\\n")) {
                String line = satir.trim();

                if(!line.startsWith("TAKIM|")) continue;

                String[] f = line.split("\\|", -1);

                if(f.length >= 11) {
                    tablo.append(f[1])
                        .append(". sırada ")
                        .append(f[2])
                        .append(", ")
                        .append(f[10])
                        .append(" puanla bulunuyor. ");
                }
            }

            if(tablo.length() > 0)
                text = "Süper Lig puan durumu. " + tablo;
        }


        // Only the structured research route uses bracketed sentence-end
        // source numbers. Do not alter arrays or numbered values in ordinary replies.
        if (auditedResearch) {
            text = text.replaceAll("(?<=[.!?;:”“]) +\\[\\d+(?:, \\d+)*\\](?=\\s|$)", "");
        }

        String s = text.replaceAll("https?://\\S+", "")
            .replaceAll("[*_#`~]", "");


        s = s.replaceAll(
            "[\\x{1F000}-\\x{1FAFF}\\x{2600}-\\x{27BF}\\x{FE0F}\\x{200D}\\x{20E3}]",
            "");

        String lower = s.toLowerCase(new Locale("tr","TR"));

        boolean spor = lower.matches(
            "(?s).*(maç|skor|futbol|gol|lig|kazandı|"
            + "galibiyet|berabere|mağlup|devre|"
            + "karşılaşma|yendi|önde|geride).*"
        );

        boolean tekSkor = s.trim().matches(
            "[0-9]\\s*[-–−]\\s*[0-9]"
        );

        if(spor || tekSkor) {
            Matcher m = SKOR.matcher(s);
            StringBuffer sb = new StringBuffer();

            while(m.find()) {
                int a = Integer.parseInt(m.group(1));
                int b = Integer.parseInt(m.group(2));

                m.appendReplacement(sb,
                    SAYILAR[a]+" "+SAYILAR[b]);
            }

            m.appendTail(sb);
            s = sb.toString();
        }

        s = s.replaceAll("%\\s*(\\d+)", "yüzde $1");
        s = s.replaceAll("\\bTL\\b", "Türk lirası");

        return s.replaceAll("\\s+", " ").trim();
    }
}
