"""Real web sources retrieved 2026-12-19; Turkish paraphrases by teacher.
No whole pages copied. Review labels and group metadata are supplied manually,
not inferred by EagleAI. Duplicate groups represent publisher overlap, not
proof of independence of primary observations. Stable claims: fresh=True
means temporally applicable, not recent publication. Test not used for fit.
"""
S,C,U='support','contradict','insufficient'
Y,N,W='supported','refuted','uncertain'
SOURCES={
 'venus_nasa':('NASA','https://science.nasa.gov/venus/venus-facts/','Venüs kendi ekseninde yaklaşık 243 Dünya gününde döner, Güneş çevresinde dolanması yaklaşık 225 Dünya günü sürer. Güneş günü 117 Dünya günüdür.'),
 'venus_nasa2':('NASA','https://spaceplace.nasa.gov/all-about-venus/en/','Venüsün bir tam eksen dönüşü yaklaşık 243 Dünya günü, Güneş çevresindeki turu ise 225 Dünya günü sürer.'),
 'venus_esa':('ESA','https://blogs.esa.int/venustransit/2012/05/31/venus-and-earth-worlds-apart/','Venüsün eksen dönüş süresi 243 Dünya günü, yörünge süresi 224,7 Dünya günüdür.'),
 'mars_nasa':('NASA','https://science.nasa.gov/mars/moons/','Marsın iki doğal uydusu Phobos ve Deimostur.'),
 'mars_esa':('ESA','https://www.esa.int/Science_Exploration/Space_Science/Mars_Express/Mars_Express_tracks_the_phases_of_Phobos','Marsın iki uydusu vardır. Bunlar Phobos ile daha küçük ve uzak olan Deimostur.'),
 'mars_esa2':('ESA','https://www.esa.int/kids/en/learn/Our_Universe/Planets_and_moons/Phobos_and_Deimos','1877 yılında Asaph Hall Mars çevresinde dönen iki küçük doğal uyduyu keşfetti.'),
 'mars_origin_nasa':('NASA','https://science.nasa.gov/mars/moons/','Marsın uydularının yakalanmış asteroitler ya da Güneş sisteminin oluşumundan kalmış enkaz olabileceği düşünülüyor.'),
 'mars_origin_esa':('ESA','https://www.esa.int/media/ten-things-you-did-not-know-about-mars-10-moons','Mars uydularının kökeni kesin olarak bilinmiyor; yakalanmış asteroit veya dev bir çarpışmanın enkazı olduğu yönünde teoriler var.'),
 'ocean_noaa':('NOAA','https://oceanservice.noaa.gov/facts/howmanyoceans.html','Dünya yüzeyinin yaklaşık yüzde 71 kadarını tek bir küresel okyanus kaplar.'),
 'ocean_usgs':('USGS','https://www.usgs.gov/programs/cmhrp/news/top-10-things-you-didnt-know-about-ocean','Okyanus Dünya yüzeyinin yüzde 71 kadarını kaplar ve yeryüzündeki suyun yaklaşık yüzde 96,5 kadarını içerir.'),
 'ocean_noaa2':('NOAA','https://www.noaa.gov/jetstream/ocean','Okyanus Dünya yüzeyinin yaklaşık yüzde 71 kadarını kaplar ve toplam suyun yüzde 97 den fazlasını içerir.'),
 'boil_usgs':('USGS','https://www.usgs.gov/observatories/yvo/news/how-hot-are-yellowstones-boiling-waters-some-are-hotter-others','Saf su deniz seviyesinde 100 derece Celsius, yaklaşık 2200 metre yükseklikteki Yellowstone koşullarında ise yaklaşık 93 derece Celsius sıcaklıkta kaynar. Basınç arttıkça kaynama sıcaklığı artar.'),
 'boil_openstax':('OpenStax','https://openstax.org/books/chemistry-atoms-first/pages/10-3-phase-transitions','Daha düşük atmosfer basıncında su daha düşük sıcaklıkta kaynar; Leadville örneğinde yaklaşık 90 derece Celsius.'),
 'pluto_iau':('IAU','https://www.iau.org/IAU/Iau/News/PR2006/iau-2006-general-assembly-resolution-votes.aspx','2006 yılındaki IAU 6A kararı Plütonu cüce gezegen olarak tanımlar.'),
 'pluto_iau2':('IAU','https://iau.org/IAU/IAU/Astronomy-FAQs/FAQs.aspx?hkey=b39a794c-29ca-40aa-a156-f5a8e4ffa688','IAU 2006 yılından beri Güneş sisteminde gezegen tanımını değiştirmedi. Plüton gezegen tanımının üçüncü koşulunu karşılamaz.'),
}

def case(name,claim,expected,refs):
    return dict(name=name,claim=claim,expected=expected,records=[dict(group=SOURCES[k][0],url=SOURCES[k][1],passage=SOURCES[k][2],stance=stance,quality='reviewed',fresh=True) for k,stance in refs])
REAL=[
 case('Venus rotation','Venüsün eksen dönüşü yaklaşık 243 Dünya günü sürer.',Y,[('venus_nasa',S),('venus_esa',S)]),
 case('Venus orbit confusion','Venüsün eksen dönüşü yaklaşık 225 Dünya günü sürer.',N,[('venus_nasa',C),('venus_esa',C)]),
 case('Venus unrelated property','Venüsün yüzey sıcaklığı 243 derece Celsius olur.',W,[('venus_nasa',U),('venus_esa',U)]),
 case('Venus same publisher','Venüsün eksen dönüşü yaklaşık 243 Dünya günü sürer.',W,[('venus_nasa',S),('venus_nasa2',S)]),
 case('Mars count','Marsın iki doğal uydusu vardır.',Y,[('mars_nasa',S),('mars_esa',S)]),
 case('Mars wrong count','Marsın üç doğal uydusu vardır.',N,[('mars_nasa',C),('mars_esa',C)]),
 case('Mars unsupported origin certainty','Marsın uydularının kesin olarak yakalanmış asteroitler olduğu kanıtlanmıştır.',W,[('mars_origin_nasa',U),('mars_origin_esa',U)]),
 case('Mars duplicate publisher','Marsın iki doğal uydusu vardır.',W,[('mars_esa',S),('mars_esa2',S)]),
 case('Ocean surface','Dünya yüzeyinin yaklaşık yüzde 71 kadarını okyanus kaplar.',Y,[('ocean_noaa',S),('ocean_usgs',S)]),
 case('Ocean percentage confusion','Dünya yüzeyinin yaklaşık yüzde 96,5 kadarını okyanus kaplar.',N,[('ocean_noaa',C),('ocean_usgs',C)]),
 case('Ocean unrelated temperature','Okyanusların ortalama sıcaklığı 71 derece Celsius olur.',W,[('ocean_noaa',U),('ocean_usgs',U)]),
 case('Ocean duplicate publisher','Dünya yüzeyinin yaklaşık yüzde 71 kadarını okyanus kaplar.',W,[('ocean_noaa',S),('ocean_noaa2',S)]),
 case('Boiling pressure','Daha düşük atmosfer basıncı altında saf su daha düşük sıcaklıkta kaynar.',Y,[('boil_usgs',S),('boil_openstax',S)]),
 case('Boiling false universal','Saf su her rakımda 100 derece Celsius sıcaklıkta kaynar.',N,[('boil_usgs',C),('boil_openstax',C)]),
 case('Boiling unrelated freezing','Saf su her rakımda 0 derece Celsius sıcaklıkta donar.',W,[('boil_usgs',U),('boil_openstax',U)]),
 case('Pluto same authority','IAU kararına göre Plüton cüce gezegendir.',W,[('pluto_iau',S),('pluto_iau2',S)]),
]
