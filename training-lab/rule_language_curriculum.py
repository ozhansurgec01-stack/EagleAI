"""Teacher Turkish sentence-role annotations. All examples fictional.
P=antecedent, C=consequent, F=asserted fact, Q=query, O=other.
Sentence categories distinguish rules, facts, questions and unsupported text.
"""
import re

def record(kind,s):
    ts=[];ys=[];pos=0
    def add(text,k):
        tokens=re.findall(r'\w+|[^\w\s]',text,re.UNICODE);ts.extend(tokens);ys.extend([k]*len(tokens))
    for m in re.finditer(r'\[([PCFQ]):([^\]]+)\]',s):
        add(s[pos:m.start()],'O');add(m.group(2),m.group(1));pos=m.end()
    add(s[pos:],'O');return dict(kind=kind,tokens=ts,tags=ys,text=' '.join(ts))
RULES=[
'Eğer [P:panel açık] ise [C:ekran parlak].',
'[P:kapı kilitli] ise [C:alarm etkin].',
'[P:depo doluysa] [C:pompa durur].',
'[P:pil boşsa] [C:cihaz kapanır].',
'[P:anahtar çevrilirse] [C:ışık yanar].',
'[P:musluk açılırsa] [C:su akar].',
'[P:hazne boşsa] [C:uyarı çıkar].',
'[P:fan çalışırsa] [C:hava dolaşır].',
'[P:sensör aktifse] [C:sistem hazır].',
'[P:zemin ıslaksa] [C:zemin kaygan].',
'Eğer [P:kablo bağlı] ve [P:motor hazır] ise [C:makine çalışır].',
'[P:kapak kapalı] ve [P:mandal kilitli] ise [C:kutu güvenli].',
'[P:toprak kuru] ve [P:hava sıcak] ise [C:bitki solar].',
'[P:ışık yanar] ve [P:ekran açık] ise [C:istasyon etkin].',
'[P:şalter açık] ve [P:pil dolu] ise [C:modül çalışır].',
'[P:hat dolu] ve [P:vanalar açık] ise [C:sıvı akar].',
'[P:kapı kapalı değilse] [C:alarm çalışır].',
'[P:ekran etkin değilse] [C:uyarı yanar].',
'[P:sensör çalışmazsa] [C:kayıt durur].',
'[P:cihaz arızalı] ise [C:cihaz hazır değil].',
'[P:anahtar takılı] ise [C:kilit kapalı değil].',
'[P:kutu mühürlü] ise [C:kutu açık değil].',
'[C:bildirim çıkar], eğer [P:kapak açıksa].',
'[C:cihaz çalışır], eğer [P:pil doluysa].',
'[C:oda aydınlık], eğer [P:lamba yanarsa].',
'[C:depo güvenli], eğer [P:kapı kapalı] ve [P:kilit sağlamsa].',
'[P:motor durursa] o zaman [C:çark durur].',
'Kural şu: [P:kart geçerli] ise [C:geçiş açık].',
'Kural olarak [P:basınç yüksekse] [C:gösterge kırmızı].',
'[P:valf açık] olduğunda [C:akış başlar].',
'[P:oda karanlık] olduğunda [C:lamba yanar].',
'[P:kapak gevşekse] [C:kapak güvenli değil].',
'[P:batarya dolu] ise [C:verici aktif].',
'[P:havalandırma açık] ve [P:filtre temiz] ise [C:oda serin].',
'[P:zemin kuru] ise [C:zemin ıslak değil].',
'[P:kol aşağı] ise [C:mandal açık].',
'Eğer [P:kapı açık değil] ise [C:kapı kapalı].',
'[P:üye kayıtlı] ise [C:kart geçerli].',
'[P:cihaz etkin] olduğunda [C:ekran yanar].',
'[C:istasyon hazır], eğer [P:jeneratör çalışır] ise.',
]
FACTS=[
'[F:panel açık].','[F:depo dolu].','[F:pil boş].','[F:anahtar çevrilir].','[F:fan çalışır].','[F:zemin ıslak].','[F:kablo bağlı].','[F:motor hazır].','[F:sensör aktif].','[F:oda karanlık].','[F:kapak kapalı].','[F:kutu açık değil].','[F:cihaz hazır değil].','[F:ekran etkin değil].','[F:sensör çalışmaz].','[F:şalter açık].','[F:pil dolu].','[F:mandal kilitli].','[F:ışık yanar].','[F:kart geçerli].','Şu an [F:filtre temiz].','[F:basınç yüksek].','Bilgi: [F:oda serin].','[F:sıvı akar].','[F:hat dolu].','[F:kol aşağı].','[F:üye kayıtlı].','[F:jeneratör çalışır].','[F:batarya dolu].','[F:verici aktif].','[F:lamba yanar].','[F:alarm etkin].',
]
QUERIES=[
'[Q:ekran parlak] mı?','[Q:pompa durur] mu?','[Q:ışık yanar] mı?','[Q:su akar] mı?','[Q:sistem hazır] mı?','[Q:zemin kaygan] mı?','[Q:makine çalışır] mı?','[Q:kutu güvenli] mi?','[Q:cihaz hazır] mı?','[Q:kilit kapalı] mı?','[Q:ekran etkin] mi?','[Q:uyarı yanar] mı?','[Q:kayıt durur] mu?','[Q:bildirim çıkar] mı?','[Q:istasyon etkin] mi?','[Q:kapı kapalı] mı?','Peki [Q:oda aydınlık] mı?','Şimdi [Q:geçiş açık] mı?','[Q:gösterge kırmızı] mı?','[Q:akış başlar] mı?','[Q:kapak güvenli] mi?','[Q:verici aktif] mi?','[Q:oda serin] mi?','[Q:zemin ıslak] mı?','[Q:mandal açık] mı?','[Q:cihaz kapanır] mı?','[Q:istasyon hazır] mı?','[Q:filtre temiz] mi?','[Q:cihaz çalışır] mı?','[Q:kapı açık değil] mi?',
]
UNKNOWN=[
'Panel açık olabilir.','Pil dolu mu bilmiyorum.','Kutu açık olduğu iddia edildi.','Kapı açıkken alarm çaldı; neden bilinmiyor.','Sensörün aktif olduğu doğrulanmadı.','Kapı açık ve pencere kapalı; aralarında ilişki olabilir.','Alarm etkinse kapı açıktır demek için yeterli kanıt yok.','Oda aydınlık olabilir ama bakmadım.','Ekranın etkin olup olmadığı bilinmiyor.','Cihaz kapanmış olabilir.','Cihazın kapanması pilin boşalmasından sonra görüldü.','Fanın çalışması ile hava dolaşımı ilişkili olabilir.','Eğer yağmur yağarsa ne olur?','Kutu güvenli değil mi bilmiyorum.','Kapak açık olduğunda alarmın çalıştığı henüz doğrulanmadı.','Kamera açık mı kapalı mı belli değil.','Lambanın yanması gerektiği söyleniyor.','Şalter açık mı bilmiyoruz.','Sistem hazır olursa belki ekran yanar.','Kapak açık olması için kilit sağlam olmalı.','Yalnızca kapı kapalıysa alarm etkin.','Cihaz hazır olmadıkça çalışmaz.','Gözlem: panel açıkken lamba da yanıyor.','Motorun çalışması kesinleşmedi.','Kutu kapalıysa ışık yanar diye düşünüyorum.','Filtre temiz olduğunda sistemin çalışması tahmin ediliyor.','Verici ya aktif ya pasif.','Ekran açık gibi görünüyor.','Hat dolu olduğu varsayılıyor.','Belki çark durur.',
]
TRAIN=[record('rule',s) for s in RULES]+[record('fact',s) for s in FACTS]+[record('query',s) for s in QUERIES]+[record('unknown',s) for s in UNKNOWN]
FRESH=[record(kind,s) for kind,s in [
('rule','Eğer [P:atölye açık] ise [C:tezgah hazır].'),('rule','[P:hortum bağlıysa] [C:akış sürekli].'),('rule','[P:çekmece kapalı] ve [P:sürgü sağlam] ise [C:çekmece güvenli].'),('rule','[C:pano aydınlık], eğer [P:diyot yanarsa].'),('rule','[P:değirmen etkin] olduğunda [C:kol döner].'),('rule','[P:raf sağlam değilse] [C:uyarı etkin].'),('rule','[P:koridor boş] ise [C:geçiş kapalı değil].'),('rule','[P:kapı sıkışırsa] o zaman [C:oda kapalı].'),('fact','[F:atölye açık].'),('fact','[F:hortum bağlı].'),('fact','[F:sürgü sağlam].'),('fact','[F:raf sağlam değil].'),('fact','[F:diyot yanar].'),('fact','[F:değirmen etkin].'),('query','[Q:tezgah hazır] mı?'),('query','Peki [Q:çekmece güvenli] mi?'),('query','[Q:pano aydınlık] mı?'),('query','[Q:uyarı etkin] mi?'),('query','[Q:geçiş kapalı] mı?'),('query','[Q:kol döner] mi?'),('unknown','Atölye açık olabilir.'),('unknown','Çekmece güvenli olduğu söyleniyor.'),('unknown','Pano aydınlıkken diyot görüldü.'),('unknown','Rafın sağlamlığı bilinmiyor.'),('unknown','Geçiş kapalıysa uyarı etkin olabilir ama doğrulanmadı.'),('unknown','Sadece koridor boşsa geçiş açık.'),
]]
