"""Fresh real-web evaluation after lesson 5. Human-paraphrased Turkish passages;
same-source duplicate test cases are intentional. No topic shared with REAL.
"""
from real_source_test import S,C,U,Y,N,W
A={
'oct_si':('Smithsonian','https://www.si.edu/object/8-mind-boggling-facts-about-octopus%3Ayt_qeP2uWZt3fg','Ahtapotların üç kalbi, mavi kanı ve sekiz kolu vardır.'),
'oct_si2':('Smithsonian','https://www.si.edu/object/octopus%3Anmnheducation_10011098','Ahtapotun üç kalbi vardır. Sekiz kolun her birinde bir sinir hücresi kümesi bulunur.'),
'oct_shedd':('Shedd Aquarium','https://www.sheddaquarium.org/animals/octopus','Ahtapotlarda üç kalp vardır: ikisi solungaçlara, biri organlara kan pompalar.'),
'sound_nasa':('NASA','https://www.nasa.gov/wp-content/uploads/2018/07/speed_of_sound_9-12.pdf#page=3','Ses titreşimlerle oluşur ve katı, sıvı veya gaz ortamında iletilebilir. Vakumda ses ilerleyemez.'),
'sound_nasa2':('NASA','https://nasaeclips.arc.nasa.gov/shared_assets/resources/sound-waves-and-medium-teacher-packet/nasa-spotlite-sound-interactive-lesson-teacher-packet-508.pdf#page=6','Vakum gibi bir maddesel ortamın bulunmadığı yerde ses iletilemez.'),
'sound_cambridge':('Cambridge University Press','https://www.cambridge.org/core/books/abs/fundamentals-of-noise-and-vibration-analysis-for-engineers/sound-waves-a-review-of-some-fundamentals/4AD29DCC9979DED6E26B33F9A3FEE87F','Ses basınç dalgasıdır; moleküllerin hareketinden dolayı elastik bir ortamda yayılır ve vakumdan geçemez.'),
'whale_noaa':('NOAA','https://www.fisheries.noaa.gov/species/blue-whale','Mavi balina yeryüzünün en büyük hayvanıdır. Yaşam süresi tahmini olarak 80 ile 90 yıldır.'),
'whale_noaa2':('NOAA','https://repository.library.noaa.gov/view/noaa/35695/noaa_35695_DS1.pdf#page=12','Mavi balina, yeryüzünde yaşamış en büyük hayvan olarak tanıtılır.'),
'whale_si':('Smithsonian','https://ocean.si.edu/ocean-life/marine-mammals/what-largest-whale-cetacea-size-comparison-chart','Gezegenimizde yaşamış olduğu bilinen en büyük hayvan mavi balinadır; yaklaşık 30 metreye ulaşabilir.'),
}
def case(name,claim,expected,refs):
    return dict(name=name,claim=claim,expected=expected,records=[dict(group=A[k][0],url=A[k][1],passage=A[k][2],stance=stance,quality='reviewed',fresh=True) for k,stance in refs])
REAL2=[
case('Octopus hearts','Ahtapotlarda 3 kalp bulunur.',Y,[('oct_si',S),('oct_shedd',S)]),
case('Octopus wrong hearts','Ahtapotların 8 kalbi vardır.',N,[('oct_si',C),('oct_shedd',C)]),
case('Octopus unsupported property','Ahtapotlar 3 yıl yaşar.',W,[('oct_si',U),('oct_shedd',U)]),
case('Octopus duplicate publisher','Ahtapotların üç kalbi vardır.',W,[('oct_si',S),('oct_si2',S)]),
case('Sound vacuum','Ses vakumda yayılamaz.',Y,[('sound_nasa',S),('sound_cambridge',S)]),
case('Sound false claim','Ses vakumda yayılır.',N,[('sound_nasa',C),('sound_cambridge',C)]),
case('Sound unrelated speed','Ses havada saniyede 100 metre ilerler.',W,[('sound_nasa',U),('sound_cambridge',U)]),
case('Sound duplicate publisher','Ses boşlukta iletilemez.',W,[('sound_nasa',S),('sound_nasa2',S)]),
case('Blue whale size','Mavi balina bilinen en büyük hayvandır.',Y,[('whale_noaa',S),('whale_si',S)]),
case('Blue whale denial','Mavi balina en büyük hayvan değildir.',N,[('whale_noaa',C),('whale_si',C)]),
case('Blue whale unsupported age','Mavi balinanın gebelik süresi 80 gündür.',W,[('whale_noaa',U),('whale_si',U)]),
case('Blue whale duplicate publisher','Mavi balina en büyük hayvandır.',W,[('whale_noaa',S),('whale_noaa2',S)]),
]
