package com.eagleai.borclar;

final class ConversationUiPolicy {
    private ConversationUiPolicy() {}
    static boolean explicitImages(String question) {
        if (question == null) return false;
        String q=ProfileMemory.norm(question);
        return q.matches("(?s).*\\b(?:gorsel\\w*|fotograf\\w*|resim\\w*|resm\\w*)\\s+(?:(?:da|de|lutfen)\\s+)?(?:goster\\w*|paylas\\w*|ekle\\w*|bul\\w*)\\b.*")
            || q.matches("(?s).*\\b(?:gorsellerle|fotograflarla|resimlerle)\\s+(?:birlikte\\s+)?(?:anlat\\w*|acikla\\w*|tanit\\w*)\\b.*");
    }
    static boolean calculationText(String text) {
        if (text == null) return false;
        String q=ProfileMemory.norm(text);
        // A clarification mentioning a calculation isn't a result.
        return q.matches("(?s).*\\bhesaplama\\s+sonucu\\s*[:=]\\s*[+-]?\\d.*");
    }
}
