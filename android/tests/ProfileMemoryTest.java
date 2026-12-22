package com.eagleai.borclar;
import java.util.HashMap;
import java.util.Map;

public final class ProfileMemoryTest {
    private static void check(boolean c) { if (!c) throw new AssertionError(); }
    static final class Local implements ProfileMemory.Store {
        final Map<String,String> data=new HashMap<>();
        boolean fail;
        public String get(String k) {return data.get(k);}
        public boolean put(String k,String v) {if(fail)return false;data.put(k,v);return true;}
        public boolean remove(String k) {if(fail)return false;data.remove(k);return true;}
        public boolean clear() {if(fail)return false;data.clear();return true;}
    }
    public static void main(String[] args) {
        Local store=new Local();
        ProfileMemory p=new ProfileMemory(store);
        check(p.reply("Benim adım ne?").contains("henüz"));
        check(p.reply("Adım Deneme") == null);
        check(store.data.isEmpty());
        check(p.reply("Bana Örnek diye hitap et").contains("Örnek"));
        check(new ProfileMemory(store).reply("Merhaba").contains("Örnek"));
        check(p.reply("Unutma: mesleğim mobilya boya").contains("mobilya boya"));
        check(p.reply("Hafızaya ekle: ilgi alanım astronomi").contains("astronomi"));
        check(new ProfileMemory(store).reply("Nelerle ilgileniyorum?").contains("astronomi"));
        check(p.reply("Unutma: adım Yeni Ad").contains("Yeni Ad"));
        check(!p.reply("Adım ne?").contains("Örnek"));
        check(p.reply("Bana kısa cevaplar ver")==null); // no implicit persistent setting
        check(p.preference().isEmpty());
        check(p.reply("Unutma: kısa cevapları tercih ederim").contains("kısa"));
        check(new ProfileMemory(store).preference().equals("brief"));
        check(p.reply("Unutma: şifrem 123456").contains("kaydetmiyorum"));
        check(p.reply("Unutma: adım 123456").contains("kaydetmedim"));
        check(store.data.size()==4);
        check(p.reply("Adımı unut").contains("kaldırdım"));
        check(!p.greeting().contains("Yeni Ad"));
        check(p.reply("Kişisel tercihlerimi unut").contains("temizledim"));
        check(store.data.isEmpty());
        store.fail=true;
        check(p.reply("Bana Deneme diye hitap et").contains("kaydedemedim"));
        check(store.data.isEmpty());
    }
}
