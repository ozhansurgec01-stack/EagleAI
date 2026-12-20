"""Fresh real-source test, retrieved 2026-12-20. Teacher paraphrases, no copied pages.
Each passage has a different topic from the lesson-11 test.
"""
from polarity_curriculum import S,C,U
SOURCES={
 'coral':('Smithsonian','https://ocean.si.edu/ocean-life/invertebrates/what-coral-coral-polyp-and-zooxanthellae','Mercanlar hayvandır. Tropik resif oluşturan mercanların dokusunda küçük bitki benzeri canlılar yaşar. Bu algler mercanlara besin sağlar, mercan ise alglere yaşam alanı sunar.'),
 'spiders':('American Museum of Natural History','https://www.amnh.org/content/download/40245/587087/file/spiders-alive2.pdf#page=2','Örümcekler böcek değildir, örümceğimsiler sınıfına aittir. Böceklerin altı bacağı vardır; örümceklerin sekiz bacağı bulunur.'),
 'lightning':('NWS','https://www.weather.gov/safety/lightning-myths','Yaygın bir inanış yıldırımın aynı yere iki kez düşmediğini söyler. Bu inanış yanlıştır: yıldırım aynı yere defalarca düşebilir. Özellikle yüksek ve tek başına duran nesnelerde bu durum görülür.'),
 'magma':('USGS','https://www.usgs.gov/faqs/what-difference-between-magma-and-lava','Bilim insanları yer altında bulunan erimiş kayaya magma adını verir. Yeryüzüne çıkan erimiş kaya ise lav olarak adlandırılır.'),
}
CLAIMS={
 'coral':[('Mercanlar hayvandır.',S),('Mercanlar bitkidir.',C),('Algler mercanlara besin sağlar.',S),('Algler mercanlara besin sağlamaz.',C),('Mercanlar her yıl 10 santimetre büyür.',U),('Mercanların yaşadığı denizlerin tuzluluğu yüzde 5 tir.',U)],
 'spiders':[('Örümcekler böcek değildir.',S),('Örümcekler böcektir.',C),('Örümceklerin sekiz bacağı bulunur.',S),('Örümceklerin altı bacağı vardır.',C),('Örümcekler ortalama üç yıl yaşar.',U),('Örümceklerin görme mesafesi 10 metredir.',U)],
 'lightning':[('Yıldırım aynı yere birden fazla kez düşebilir.',S),('Yıldırım aynı yere iki kez düşemez.',C),('Yüksek ve tek başına duran nesnelere tekrar yıldırım düşebilir.',S),('Yıldırım aynı yere defalarca düşmez.',C),('Yıldırımın ortalama gerilimi 100 volttur.',U),('Yıldırımın sıcaklığı 2000 derecedir.',U)],
 'magma':[('Yer altındaki erimiş kaya magma olarak adlandırılır.',S),('Yer altındaki erimiş kaya lav olarak adlandırılır.',C),('Yeryüzüne ulaşan erimiş kaya lavdır.',S),('Yeryüzüne ulaşan erimiş kaya magma olarak adlandırılır.',C),('Magmanın sıcaklığı 800 derecedir.',U),('Lavların katılaşma süresi 30 dakikadır.',U)],
}
FRESH=[dict(topic=t,source=SOURCES[t][0],url=SOURCES[t][1],passage=SOURCES[t][2],claim=c,label=k) for t,claims in CLAIMS.items() for c,k in claims]
