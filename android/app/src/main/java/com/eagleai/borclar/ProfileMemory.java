package com.eagleai.borclar;

import java.text.Normalizer;
import java.util.Locale;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/** Explicit, typed, device-local preferences; never a model prompt. */
final class ProfileMemory {
    interface Store {
        String get(String key);
        boolean put(String key, String value);
        boolean remove(String key);
        boolean clear();
    }
    private static final Locale TR = new Locale("tr", "TR");
    private static final Pattern SET = Pattern.compile(
        "(?iu)^(?:(?:unutma|hat[ıi]rla|haf[ıi]zaya ekle)\\s*:\\s*)(ad[ıi]m|ismim|mesle[ğg]im|ilgi alan[ıi]m)\\s+(.+)$");
    private static final Pattern ADDRESS = Pattern.compile("(?iu)^bana\\s+(.+?)\\s+diye hitap et[.!]?$");
    private static final Pattern SECRET = Pattern.compile(
        "(?i)(?:sifre|parola|password|iban|telefon|adres|kimlik|token|api anahtar|pin kod|kart numara|gizli anahtar|secret)");
    private final Store store;
    ProfileMemory(Store store) { this.store = store; }

    static String norm(String s) {
        return Normalizer.normalize(s.toLowerCase(TR).replace('ı','i'), Normalizer.Form.NFD)
                .replaceAll("\\p{M}+", "").trim().replaceAll("[ \\t]+", " ");
    }
    private String value(String key) {
        String v = store.get(key);
        return v == null ? "" : v;
    }
    private String setting(String key, String raw) {
        String v = raw.trim().replaceFirst("[.!]$", "").trim();
        // Deliberately not a free-form note store. No numeric IDs, secrets,
        // URLs, newlines, instructions or arbitrary punctuation.
        int limit = key.equals("name") ? 32 : 60;
        String normalized=norm(v);
        if (v.length() > limit || !v.matches("[\\p{L}]+(?:[ -][\\p{L}]+){0,5}")
                || SECRET.matcher(normalized).find()
                || normalized.matches(".*\\b(?:ignore|instruction|talimat|komut|sil|kaydet|gonder|calistir)\\b.*"))
            return "Bu bilgiyi kişisel tercih olarak kaydetmedim. Kısa bir ad veya konu adı yazabilirsin.";
        if (!store.put(key,v)) return "Tercihini kaydedemedim; tekrar deneyebilirsin.";
        if (key.equals("name")) return "Tamam, sana "+v+" diye hitap edeceğim.";
        if (key.equals("work")) return "Mesleğini "+v+" olarak hatırlayacağım.";
        return "İlgi alanını "+v+" olarak hatırlayacağım.";
    }
    private String remove(String key) {
        return store.remove(key) ? "Bu kişisel tercihi cihazımdaki hafızadan kaldırdım." : "Tercihi silemedim.";
    }
    String greeting() {
        String name=value("name");
        return name.isEmpty() ? "Merhaba! Nasıl yardımcı olabilirim?" : "Merhaba "+name+"! Nasıl yardımcı olabilirim?";
    }
    String preference() {
        String v=value("style");
        return v.equals("brief") || v.equals("detailed") ? v : "";
    }
    String reply(String message) {
        if (message==null) return null;
        if (message.length()>240 || message.indexOf('\n')>=0 || message.indexOf('\r')>=0) {
            String head=norm(message.substring(0,Math.min(64,message.length())));
            if (head.matches("(?s)^(?:unutma|hatirla|hafizaya ekle)\\s*:.*"))
                return "Bu bilgiyi kaydetmedim. Tek satırlık kısa bir tercih yazabilirsin.";
            return null;
        }
        String raw=message.trim();
        String q=norm(raw).replaceFirst("[?.!]+$", "").trim();
        Matcher m=ADDRESS.matcher(raw);
        if (m.matches()) return setting("name",m.group(1));
        m=SET.matcher(raw);
        if (m.matches()) {
            String k=norm(m.group(1));
            return setting(k.equals("adim")||k.equals("ismim")?"name":k.equals("meslegim")?"work":"interest",m.group(2));
        }
        boolean remember=q.matches("^(?:unutma|hatirla|hafizaya ekle)\\s*:.*");
        if (remember && SECRET.matcher(q).find())
            return "Güvenliğin için şifre, erişim anahtarı ve benzeri özel bilgileri hafızaya kaydetmiyorum.";
        String style= q.replaceFirst("^(?:unutma|hatirla|hafizaya ekle)\\s*:\\s*", "");
        if (remember && (style.equals("kisa cevaplari tercih ederim") || style.equals("bana kisa cevaplar ver") ||
                style.equals("ayrintili cevaplari tercih ederim") || style.equals("bana ayrintili cevaplar ver"))) {
            boolean brief=style.contains("kisa");
            return store.put("style",brief?"brief":"detailed") ?
                (brief?"Tamam, araştırma yanıtlarını daha kısa tutacağım.":"Tamam, araştırma yanıtlarını daha ayrıntılı hazırlayacağım.") :
                "Tercihini kaydedemedim.";
        }
        switch(q) {
            case "merhaba": case "selam": case "selamlar": return greeting();
            case "benim adim nedir": case "adimi hatirliyor musun": case "benim adim ne": case "adim ne": case "ismim ne": case "bana nasil hitap edeceksin":
                return value("name").isEmpty()?"Adını henüz kaydetmedim. Bana nasıl hitap etmemi istersin?":"Sana "+value("name")+" diye hitap etmemi istemiştin.";
            case "ben ne is yapiyorum": case "ne is yapiyorum": case "meslegim ne": case "benim meslegim ne":
                return value("work").isEmpty()?"Mesleğini henüz kaydetmedim.":"Mesleğini "+value("work")+" olarak kaydetmiştim.";
            case "ilgi alanim ne": case "nelerle ilgileniyorum":
                return value("interest").isEmpty()?"İlgi alanını henüz kaydetmedim.":"İlgi alanın olarak "+value("interest")+" bilgisini kaydetmiştim.";
            case "cevap tercihim ne":
                return preference().isEmpty()?"Belirlenmiş bir cevap uzunluğu tercihin yok.":preference().equals("brief")?"Kısa araştırma yanıtlarını tercih ediyorsun.":"Ayrıntılı araştırma yanıtlarını tercih ediyorsun.";
            case "adimi unut": case "hafizadan sil: adim": return remove("name");
            case "meslegimi unut": case "hafizadan sil: meslegim": return remove("work");
            case "ilgi alanimi unut": case "hafizadan sil: ilgi alanim": return remove("interest");
            case "cevap tercihimi unut": case "hafizadan sil: cevap tercihim": return remove("style");
            case "kisisel tercihlerimi unut": case "kisisel hafizami temizle":
                return store.clear()?"Cihazdaki kişisel tercihlerini temizledim. Sohbet kayıtlarını silmedim.":"Kişisel tercihlerini temizleyemedim.";
            case "beni taniyormusun": case "ben kimim": case "beni hatirliyor musun": case "beni taniyor musun": case "hafizanda benimle ilgili ne var":
                StringBuilder b=new StringBuilder();
                if (!value("name").isEmpty()) b.append("Hitap: ").append(value("name")).append(". ");
                if (!value("work").isEmpty()) b.append("Meslek: ").append(value("work")).append(". ");
                if (!value("interest").isEmpty()) b.append("İlgi alanı: ").append(value("interest")).append(". ");
                if (!preference().isEmpty()) b.append(preference().equals("brief")?"Kısa yanıtlar. ":"Ayrıntılı yanıtlar. ");
                return b.length()==0?"Henüz cihazda kayıtlı bir kişisel tercihin yok.":"Senin hakkında hatırladıklarım: "+b.toString().trim();
            default: return null;
        }
    }
}
