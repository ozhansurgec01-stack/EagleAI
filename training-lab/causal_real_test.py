"""Teacher Turkish paraphrases from real sources retrieved 2026-12-20.
Candidate event pairs are manually supplied. No autonomous web use.
Labels concern stated causal direction; unrelated and reversed are explicit.
"""
from causal_curriculum import pair,F,R,U
SOURCES={
 'quake':('USGS','https://www.usgs.gov/faqs/what-earthquake-and-what-causes-them-happen','Fay üzerinde gerçekleşen ani kayma depreme neden olur. Deprem sırasında açığa çıkan enerji dalgalar halinde yayılır ve yerin sarsılmasına yol açar.'),
 'greenhouse':('NASA','https://science.nasa.gov/climate-change/faq/what-is-the-greenhouse-effect/','Sera gazları Dünya yüzeyine yakın ısının tutulmasını sağlar. Atmosferdeki karbondioksitin artması daha fazla ısının tutulmasına neden olur. Fazladan tutulan ısı sıcaklıkların yükselmesine yol açar.'),
 'tide':('NOAA','https://oceanservice.noaa.gov/facts/tides.html','Gelgitlerin nedeni Ay ve Güneşin kütleçekim kuvvetleridir. Bu kuvvetler okyanusta çok uzun periyotlu dalgalar oluşturur. Dalgalar kıyılara ulaşınca deniz yüzeyinin düzenli yükseliş ve alçalışı görülür.'),
 'wind':('US Department of Energy','https://www.energy.gov/cmei/systems/how-do-wind-turbines-work','Rüzgar türbinin kanatlarını döndürür. Kanatların dönmesi jeneratörü döndürür. Jeneratörün dönmesi elektrik üretimini sağlar.'),
}
EVENTS={
 'quake':[('fay üzerinde ani kayma','deprem',F),('deprem','fay üzerinde ani kayma',R),('enerji dalgalarının yayılması','yerin sarsılması',F),('yerin sarsılması','enerji dalgalarının yayılması',R),('fay üzerinde ani kayma','sıcaklığın yükselmesi',U),('deprem','okyanusta gelgit',U)],
 'greenhouse':[('karbondioksitin artması','daha fazla ısının tutulması',F),('daha fazla ısının tutulması','karbondioksitin artması',R),('fazladan tutulan ısı','sıcaklıkların yükselmesi',F),('sıcaklıkların yükselmesi','fazladan tutulan ısı',R),('sera gazları','rüzgarın yönünün değişmesi',U),('sıcaklıkların yükselmesi','deniz suyunun tuzluluğunun artması',U)],
 'tide':[('Ay ve Güneşin kütleçekim kuvvetleri','gelgitler',F),('gelgitler','Ay ve Güneşin kütleçekim kuvvetleri',R),('dalgaların kıyılara ulaşması','deniz yüzeyinin düzenli yükseliş ve alçalışı',F),('deniz yüzeyinin düzenli yükseliş ve alçalışı','dalgaların kıyılara ulaşması',R),('gelgitler','depremlerin oluşması',U),('Ay ve Güneşin kütleçekim kuvvetleri','yağmurun yağması',U)],
 'wind':[('rüzgar','kanatların dönmesi',F),('kanatların dönmesi','rüzgar',R),('jeneratörün dönmesi','elektrik üretimi',F),('elektrik üretimi','jeneratörün dönmesi',R),('rüzgar','hava sıcaklığının yükselmesi',U),('elektrik üretimi','yağmurun yağması',U)],
}
FRESH=[dict(pair(a,b,SOURCES[t][2],k),topic=t,source=SOURCES[t][0],url=SOURCES[t][1]) for t,rs in EVENTS.items() for a,b,k in rs]
