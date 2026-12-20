"""New real-source test (retrieved 2026-12-20), teacher Turkish paraphrases.
No verbatim page text. Distinct test topics from earlier real source lessons.
Labels indicate passage entailment only; no autonomous retrieval by EagleAI.
"""
from polarity_curriculum import S,C,U
SOURCES={
 'seasons':('NASA','https://assets.science.nasa.gov/content/dam/science/hpd/heat/uaf-coloring-book---final/Coloring%20Book%20pages%2016_17_Seasons.pdf#page=1','Mevsimler Dünya ekseninin eğikliği nedeniyle yıl boyunca bölgelerin farklı miktarlarda güneş enerjisi almasıyla oluşur. Dünya ile Güneş arasındaki mesafe mevsimlerin nedeni değildir. Kuzey yarımkürede Dünya Güneşe en uzakken yaz yaşanır.'),
 'bats':('USGS','https://www.usgs.gov/faqs/are-bats-blind','Yarasalar kör değildir. Küçük gözleri, çok az ışıkta görmelerine yardımcı olan hassas bir görüş sağlar. Görüşleri insanlarınki kadar keskin ve renkli değildir.'),
 'penguins':('Australian Antarctic Program','https://www.antarctica.gov.au/about-antarctica/animals/penguins/','Penguenler uçamayan, deniz yaşamına uyum sağlamış kuşlardır. Çok iyi yüzerler ve derine dalabilirler. Örneğin imparator penguenler 500 metreden daha derine dalabilir.'),
 'moon':('NASA','https://science.nasa.gov/moon/moonlight/','Ay kendi ışığını üretmez. Ay ışığı Güneşten yansıyan ışıktır. Ay döndüğü ve yörüngesinde ilerlediği için yüzeyinin farklı bölgelerinde gündüz ve gece oluşur.'),
 'whales':('American Museum of Natural History','https://www.amnh.org/learn-teach/resources-for-learning/hall-of-ocean-life/water-vertebrates-breathing','Balıklar solungaçlarını kullanarak sudaki çözünmüş oksijeni alır. Balinaların ve diğer deniz memelilerinin solungacı yoktur. Bu hayvanlar akciğerleriyle hava solumak için yüzeye çıkar.'),
}
CLAIMS={
 'seasons':[('Dünyanın eksen eğikliği mevsimlerin oluşmasında rol oynar.',S),('Mevsimlerin nedeni Dünya ile Güneş arasındaki mesafedir.',C),('Kuzey yarımkürede Dünya Güneşten en uzakken yaz mevsimi yaşanır.',S),('Kuzey yarımkürede Dünya Güneşten en uzakken kış mevsimi yaşanır.',C),('Dünyanın yörünge süresi tam 360 gündür.',U),('Dünya ekseninin eğiklik açısı 10 derecedir.',U)],
 'bats':[('Yarasalar görme yetisine sahiptir.',S),('Yarasalar tamamen kördür.',C),('Yarasalar az ışıkta görebilir.',S),('Yarasaların görüşü insanlarınki kadar keskin ve renklidir.',C),('Yarasaların ortalama yaşam süresi 20 yıldır.',U),('Yarasaların gözleri ultraviyole ışığı algılayabilir.',U)],
 'penguins':[('Penguenler uçamaz.',S),('Penguenler uçabilir.',C),('Penguenler iyi yüzer.',S),('Penguenler yüzemez.',C),('Penguenler saatte 30 kilometre yüzebilir.',U),('Penguenlerin yumurtadan çıkış süresi 50 gündür.',U)],
 'moon':[('Ay kendi ışığını üretmez.',S),('Ay kendi ışığını üretir.',C),('Ay ışığı Güneşten yansıyan ışıktır.',S),('Ay ışığı Güneşten yansıyan ışık değildir.',C),('Ayın yüzey sıcaklığı 35 derecedir.',U),('Ay Güneşten gelen ışığın yüzde 20 sini yansıtır.',U)],
 'whales':[('Balinalar solungaca sahip değildir.',S),('Balinalar solungaçlara sahiptir.',C),('Balinalar akciğerleriyle hava solur.',S),('Balinalar akciğerleriyle hava solumaz.',C),('Balinalar bir saat nefes tutabilir.',U),('Balinaların akciğer kapasitesi 200 litredir.',U)]}
FRESH=[dict(topic=t,source=SOURCES[t][0],url=SOURCES[t][1],passage=SOURCES[t][2],claim=c,label=k) for t,claims in CLAIMS.items() for c,k in claims]
