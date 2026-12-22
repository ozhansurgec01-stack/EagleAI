package com.eagleai.borclar;
public final class ConversationUiPolicyTest {
    static void check(boolean c) { if (!c) throw new AssertionError(); }
    public static void main(String[] args) {
        for (String q:new String[]{"Bugün çok yoruldum, biraz sohbet edelim.","İlk sorum neydi?","Satürn hakkında bilgi","Peki halkaları neden oluşuyor?","Fotoğrafçılık nedir?"})
            check(!ConversationUiPolicy.explicitImages(q));
        for (String q:new String[]{"NASA'nın gerçek fotoğraflarını göster.","Plüton hakkında görsellerle anlat","Eyfel Kulesi resmini paylaş"})
            if (!ConversationUiPolicy.explicitImages(q)) throw new AssertionError(q);
        check(!ConversationUiPolicy.calculationText("Açıklama mı, hesaplama mı, araştırma mı?"));
        check(ConversationUiPolicy.calculationText("Hesaplama sonucu: 495"));
    }
}
