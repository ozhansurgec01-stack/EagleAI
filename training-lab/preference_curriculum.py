"""Teacher examples for open key/value preference spans. All fictional values.
No fixed list of personal attributes and no real user profile data.
"""
import re

def rec(kind,s):
    ts=[];tags=[];pos=0
    def add(x,k):
        z=re.findall(r'\w+|[^\w\s]',x,re.UNICODE);ts.extend(z);tags.extend([k]*len(z))
    for m in re.finditer(r'\[([KV]):([^\]]+)\]',s):
        add(s[pos:m.start()],'O');add(m.group(2),m.group(1));pos=m.end()
    add(s[pos:],'O');return dict(kind=kind,text=' '.join(ts),tags=tags)
FACT=[
 '[K:en sevdiğim renk] [V:mavi].','[K:hitap şeklim] [V:dostum].','[K:tercih ettiğim dil] [V:Türkçe].','[K:müzik tarzım] [V:caz].','[K:en sevdiğim içecek] [V:çay].','[K:çalışma saatim] [V:sabah].','[K:tercih ettiğim yazı biçimi] [V:kısa paragraflar].','[K:en sevdiğim meyve] [V:elma].','[K:tercih ettiğim tema] [V:koyu].','[K:uygulama rengim] [V:turuncu].','[K:film türüm] [V:belgesel].','[K:kitap tercihim] [V:bilim kurgu].','[K:tercih ettiğim müzik] [V:klasik müzik].','[K:kahve tercihim] [V:şekersiz].','[K:tercih ettiğim bildirim biçimi] [V:sessiz].','[K:en sevdiğim mevsim] [V:sonbahar].','[K:varsayılan şehrim] [V:Ankara].','[K:en sevdiğim hayvan] [V:kedi].','[K:tercih ettiğim ölçü birimi] [V:santimetre].','[K:takma adım] [V:Mavi Kuş].','[K:fotoğraf tarzım] [V:minimal].','[K:sunum tercihim] [V:görsel].','[K:en sevdiğim çiçek] [V:lale].','[K:dosya biçimi tercihim] [V:pdf].','[K:tercih ettiğim ekran modu] [V:gece].','[K:konuşma tarzım] [V:samimi].','[K:video süresi tercihim] [V:kısa].','[K:en sevdiğim spor] [V:yüzme].','[K:en sevdiğim tatlı] [V:sütlaç].','[K:masaüstü temam] [V:sade].','[K:dinlenme tercihim] [V:yürüyüş].','[K:tercih ettiğim kahvaltı] [V:tost].',
]
QUERY=[
 '[K:en sevdiğim renk] ne?','[K:hitap şeklim] ne?','[K:tercih ettiğim dil] hangisi?','[K:müzik tarzım] nedir?','[K:en sevdiğim içecek] neydi?','[K:çalışma saatim] ne?','[K:tercih ettiğim yazı biçimi] nedir?','[K:en sevdiğim meyve] hangisi?','[K:tercih ettiğim tema] ne?','[K:uygulama rengim] neydi?','[K:film türüm] nedir?','[K:kitap tercihim] ne?','[K:tercih ettiğim müzik] hangisi?','[K:kahve tercihim] ne?','[K:tercih ettiğim bildirim biçimi] neydi?','[K:en sevdiğim mevsim] hangisi?','[K:varsayılan şehrim] ne?','[K:en sevdiğim hayvan] hangisi?','[K:tercih ettiğim ölçü birimi] ne?','[K:takma adım] nedir?','[K:fotoğraf tarzım] neydi?','[K:sunum tercihim] ne?','[K:en sevdiğim çiçek] hangisi?','[K:dosya biçimi tercihim] nedir?','[K:tercih ettiğim ekran modu] neydi?','[K:konuşma tarzım] ne?','[K:video süresi tercihim] nedir?','[K:en sevdiğim spor] hangisi?','[K:en sevdiğim tatlı] neydi?','[K:masaüstü temam] ne?','[K:dinlenme tercihim] ne?','[K:tercih ettiğim kahvaltı] nedir?',
]
OTHER=['Pano açık.','Hangar hazır mı?','Kutu dolu.','Dün oda serindi.','Varsayalım en sevdiğim renk kırmızı.','Renkleri anlat.','Arkadaşım mavi seviyor.','Hangi renk daha iyi?','Bir isim öner.','Film türleri nelerdir?','Tercih ettiğim dil belli değil.','Belki kahve tercihim sade.','Bu bir örnek, gerçek tercih değil.','Takma ad nedir?','Hitap biçimleri nasıl değişir?','Kalem mavi.','Dosya biçimleri nelerdir?','Dışarıda hava sıcak.','En sevdiğim müzik ne bilmiyorum.','Çalışma saatleri nasıl hesaplanır?','Tercih yapmak zor.','Bir arkadaşın adı Ali.','Güneş sarı.','Hafıza nedir?']
TRAIN=[rec('value',s) for s in FACT]+[rec('query',s) for s in QUERY]+[rec('other',s) for s in OTHER]
FRESH=[rec(k,s) for k,s in [
 ('value','[K:en sevdiğim sebze] [V:havuç].'),('query','[K:en sevdiğim sebze] hangisi?'),('value','[K:tercih ettiğim yazı tipi] [V:serif].'),('query','[K:tercih ettiğim yazı tipi] ne?'),('value','[K:en sevdiğim oyun] [V:satranç].'),('query','[K:en sevdiğim oyun] neydi?'),('value','[K:telefon temam] [V:açık].'),('query','[K:telefon temam] nedir?'),('value','[K:yürüyüş tercihim] [V:park].'),('query','[K:yürüyüş tercihim] ne?'),('value','[K:ses tercihim] [V:düşük].'),('query','[K:ses tercihim] neydi?'),('value','[K:en sevdiğim göl] [V:Abant].'),('query','[K:en sevdiğim göl] hangisi?'),('value','[K:tercih ettiğim klavye] [V:Türkçe Q].'),('query','[K:tercih ettiğim klavye] nedir?'),('other','Varsayalım telefon temam koyu.'),('other','En sevdiğim oyun henüz belli değil.'),('other','Kapı açık mı?'),('other','Bir arkadaşım satranç seviyor.'),
]]
