package com.eagleai.borclar;

public final class Lesson53PresentationTest {
    private static void expect(Object wanted, Object got) {
        if (!wanted.equals(got)) throw new AssertionError("Expected " + wanted + ", got " + got);
    }
    public static void main(String[] args) {
        expect(EvaVoicePolicy.Mode.CLOUD,EvaVoicePolicy.initial(true,true));
        expect(EvaVoicePolicy.Mode.CLOUD,EvaVoicePolicy.initial(true,false));
        expect(EvaVoicePolicy.Mode.LOCAL,EvaVoicePolicy.initial(false,true));
        expect(EvaVoicePolicy.Mode.UNAVAILABLE,EvaVoicePolicy.initial(false,false));
        expect(EvaVoicePolicy.Mode.LOCAL,EvaVoicePolicy.afterCloudFailure(true));
        expect(EvaVoicePolicy.Mode.UNAVAILABLE,EvaVoicePolicy.afterCloudFailure(false));
        expect("Kaynaklı ülke özeti • Bazı alanlar uyumlu",ResearchStatusLabel.text("country_source_profile","partial_field_agreement"));
        expect("Kaynaklı ülke özeti • Bağımsız teyit tamamlanmadı",ResearchStatusLabel.text("country_source_profile","source_reported_unverified"));
        expect("Araştırma tamamlanamadı • Doğrulanmadı",ResearchStatusLabel.text("insufficient","unverified"));
        expect("Araştırma tamamlanamadı • Doğrulanmadı",ResearchStatusLabel.text("teacher_open_typed_corroboration","unverified"));
        expect("İki yayıncı kaydı uyumlu",ResearchStatusLabel.text("teacher_open_typed_corroboration","two_publisher_typed_agreement"));
        expect("İki konu ayrı ayrı kaynaklarla karşılaştırıldı",ResearchStatusLabel.text("teacher_open_typed_comparison","two_publisher_comparison"));
        expect("Kaynak özeti • Bağımsız doğrulama yapılmadı",ResearchStatusLabel.text("single_source_extract",""));
        expect(true,ResearchStatusLabel.independentGallery("lesson56",true,true,"Kaynak bulunamadı"));
        expect(false,ResearchStatusLabel.independentGallery("lesson56",false,true,"Kaynak bulunamadı"));
        expect(false,ResearchStatusLabel.independentGallery("lesson56",true,false,"Kaynak bulunamadı"));
        expect(false,ResearchStatusLabel.independentGallery("lesson55",true,true,"Kaynak bulunamadı"));
        expect(false,ResearchStatusLabel.independentGallery("lesson56",true,true," "));
        System.out.println("Lesson 53 and 56 display and voice policy: 18/18");
    }
}
