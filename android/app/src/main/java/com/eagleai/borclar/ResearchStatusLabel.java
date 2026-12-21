package com.eagleai.borclar;

/** Exact status/verification pairs; do not infer verification from source count. */
final class ResearchStatusLabel {
    private ResearchStatusLabel() {}
    static boolean independentGallery(String version, boolean explicitImages, boolean gallery, String answer) {
        return "lesson56".equals(version) && explicitImages && gallery
                && answer != null && !answer.trim().isEmpty();
    }
    static String text(String status, String verification) {
        if ("country_source_profile".equals(status)) {
            if ("partial_field_agreement".equals(verification))
                return "Kaynaklı ülke özeti • Bazı alanlar uyumlu";
            return "Kaynaklı ülke özeti • Bağımsız teyit tamamlanmadı";
        }
        if ("official_record".equals(status)) return "Resmî katalog kaydı • Bağımsız teyit yok";
        if ("grounded".equals(status)) return "Kaynak destekli iddia • Bağımsız teyit yok";
        if ("teacher_cached_corroboration".equals(status) && "two_publisher_count_agreement".equals(verification))
            return "Önceden incelenmiş iki yayıncı kaydı uyumlu";
        if ("teacher_publisher_corroboration".equals(status) && "two_publisher_count_agreement".equals(verification))
            return "İki yayıncı kaydı uyumlu";
        if ("teacher_open_typed_corroboration".equals(status) && "two_publisher_typed_agreement".equals(verification))
            return "İki yayıncı kaydı uyumlu";
        if ("teacher_open_typed_comparison".equals(status) && "two_publisher_comparison".equals(verification))
            return "İki konu ayrı ayrı kaynaklarla karşılaştırıldı";
        if (("teacher_composed_counts".equals(status) || "teacher_cached_comparison".equals(status)) &&
                "derived_from_corroborated_counts".equals(verification))
            return "Doğrulanmış sayılardan çıkarım";
        if ("teacher_qualitative_corroboration".equals(status) && "derived_from_corroborated_relations".equals(verification))
            return "Kaynaklarla desteklenen açıklama";
        if ("unverified_source_extract".equals(status) || "single_source_extract".equals(status))
            return "Kaynak özeti • Bağımsız doğrulama yapılmadı";
        if ("headlines".equals(status)) return "Haber başlıkları • Bağımsız teyit yok";
        if ("partial".equals(status)) return "Araştırma kısmen tamamlandı • Teyit eksik";
        if ("clarification_required".equals(status)) return "Ek bilgi gerekiyor";
        return "Araştırma tamamlanamadı • Doğrulanmadı";
    }
}
