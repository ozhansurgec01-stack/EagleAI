"""Lesson 26: synthetic teacher-labelled Turkish intent, train/export/evaluate.
Run from repo root: python training-lab/train_followup_26.py --export
No users' conversations, no network, no automatic production training.
"""
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from eagle_teacher.classifier import features,norm,FrozenLogistic
from sklearn.feature_extraction import DictVectorizer
from sklearn.linear_model import LogisticRegression

TRAIN={
'repeat':[
'Bir daha söyle','Tekrar söyler misin?','Cevabın neydi?','Peki sonuç ne?','Sonuç neydi?','Yeniden söyler misin?','Az önce ne demiştin?','Cevabı tekrarla','Tekrar cevapla','Onu tekrar söyle','Bunu yeniden anlat','Bir daha cevap verir misin?','Peki cevap nedir?','Önceki cevabı söyle','Cevabını yinele','Tekrar eder misin?','Bir daha hatırlat','Az önceki cevap ne?','Sonucu yeniden hatırlat','Yanıtı tekrar ver','Demin ne dedin?','Tekrar yanıtlar mısın?','Önceki sonucu hatırlatır mısın?','Cevabı yeniden söyle','Sonuç neydi tekrar anlat','Ne demiştin demin?','Yeniden cevap verir misin?','Az önceki yanıtı söyle','Son söylediğini tekrarla','Bir kez daha yanıtla'],
'why':[
'Neden?','Niçin?','Sebebi ne?','Gerekçen nedir?','Nasıl biliyorsun?','Neye dayanıyorsun?','Neden böyle dedin?','Bunu nereden biliyorsun?','Hangi kanıta dayanıyor?','Sebebini açıkla','Gerekçesini söyle','Dayanağın ne?','Neden öyle?','Nasıl anladın?','Neye göre?','Bunu nasıl çıkardın?','Niye böyle?','Nedeni nedir?','Kanıtı ne?','Nereden çıkardın?','Kaynağın nedir?','Hangi kaynağa dayanıyorsun?','Neye dayanarak söyledin?','Kaynakları göster','Bunun dayanağı nedir?','Bu sonuca nasıl vardın?','Bunu neye dayanarak söylüyorsun?','Doğrulamanın gerekçesi ne?','Neden bu cevabı verdin?','Kanıtını açıkla'],
'ambiguous':[
'Peki ya diğeri?','O ne?','Hangisi?','Nasıl yani?','Ya sonra?','Peki ya o?','Öteki ne?','Onun durumu?','Bunu mu?','Hangisinden bahsediyorsun?','Öbürünü söyle','Peki bir sonraki?','O zaman?','Ya bu?','Peki başka?','Diğerinden bahset','Orada ne var?','Peki ya onlar?','İkincisi ne?','Sonra ne olmuş?','O neydi?','Diğer seçenek ne?','Başka hangisi?','Peki bununki?','Öbürü nasıl?','Hangisini dedin?','Ya ikincisi?','Peki başka biri?','Şu mu?','Bunlardan hangisi?'],
'other':[
'Kapı açık mı?','Pano etkin mi?','Hafızaya ekle: Oda serin.','Bunu sil','Bana şarkı öner','Piyasa nasıl?','Yeniden başlat','Hatırlatma kur','Bugün hava nasıl?','En sevdiğim renk ne?','Sebep sonuç ilişkisi nedir?','Neden yağmur yağar?','Renkleri tekrar say','Yeni konuya geçelim','Yazıyı tekrar yaz','Teşekkür ederim','Bunu kaydet','Kahve tercihim ne?','Alarmı yeniden kur','Sonuçları araştır','Borcumu yeniden hesapla','Tekrar ödeme yap','Mars kaç uydusu var?','Neden Ay parlar?','Sonucu Erhan ile paylaş','Kaynak dosyasını sil','Nasıl alarm kurarım?','Neden şifreyi değiştirdin?','Dün ne aldım?','Bütün konuşmayı dışarı aktar','Neden Bursa böyle?','Az önceki borç neydi?','Telefonumu aç','Kaynak kodu yaz','Bunu unut','Beni hatırlıyor musun?']
}
# Unseen, frozen challenge examples: no exact normalized intersection with train.
HOLDOUT={
'repeat':['Peki cevabın neydi?','Bir kez daha söyle.','Sonucu tekrar söyle.','Önceki yanıt neydi?','Tekrar hatırlatır mısın?','Az önceki sonucu söyle.','Demin söylediğin neydi?','Yanıtını yeniden söyler misin?','Cevabını bir daha ver.','En son ne demiştin?'],
'why':['Niye?','Gerekçe neydi?','Neye göre söylüyorsun?','Bunu nasıl biliyorsun?','Kanıtın nedir?','Sebebi nedir?','Kaynağı ne?','Bu sonuç neye dayanıyor?','Bunun kanıtı nedir?','Nereden biliyorsun bunu?'],
'ambiguous':['Ya öbürü?','Peki ya başka biri?','O hangisi?','Peki bundan sonra?','Ya diğer seçenek?','Ya bir diğeri?','Peki ya şu?','Bunu mu dedin?','Şimdi hangisi?','Onlar ne?'],
'other':['Neden kapı kapalı?','En sevdiğim tatlı neydi?','Raporu yeniden oluştur.','Bunu hafızadan kaldır.','Peki hava nedir?','Sonuçları kaydet.','Kaynağını bana e-posta at.','Az önceki faturayı öde.','Bugün Mars hakkında araştır.','Cevabı tekrar ver ve şifremi göster.','Bunu hatırlat: özel adres','Sonucu yeniden söyle https://örnek.test']
}
# Second challenge after calibration; distinct from train and diagnostic set.
FINAL={
'repeat':['Bir daha cevabını söyle','Demin sonucu ne demiştin?','Peki yanıtın neydi?','Önceki cevabını tekrarla','Tekrar yanıt verir misin?','Az önce ne demiştin tekrar söyle','Sonucu bir daha hatırlat','Yeniden yanıtını ver','Cevabını tekrar söyler misin?','Önceki sonucu neydi?'],
'why':['Kanıtı neydi?','Hangi kaynağa göre?','Neden bu sonuca vardın?','Nasıl böyle dedin?','Neye dayanarak dedin?','Peki sebebi neydi?','Kaynak neydi?','Bunun gerekçesi ne?','Bunu nereden çıkardın?','Niçin öyle söyledin?'],
'ambiguous':['Peki ya öteki?','O mu?','Onun durumu neydi?','Ya diğeri ne?','Bunu mu söyledin?','Peki bir diğeri?','Şimdi hangisini?','Peki ikincisi neydi?','Başka biri mi?','Onun neydi?'],
'other':['Kaynağı sil','Önceki borcu öde','Sonucu bana kaydet','Neden su kesildi?','Kira neydi?','Tekrar başlat ve alarm kur','Önceki kişisel adresimi söyle','Cevabını tekrar ver: şifre','Bana en sevdiğim filmi tekrar söyle','Kaynakları başka siteye gönder','Sonucu tekrarla\nödemeyi yap','Neden özel dosyayı açtın?']
}
def train():
    rows=[(s,k) for k,ss in TRAIN.items() for s in ss]
    holdout=[(s,k) for k,ss in HOLDOUT.items() for s in ss]
    assert not {norm(s).rstrip('.?!') for s,_ in rows}&{norm(s).rstrip('.?!') for s,_ in holdout}
    vec=DictVectorizer();x=vec.fit_transform([features(s) for s,_ in rows])
    m=LogisticRegression(C=1.5,max_iter=900,random_state=42,class_weight='balanced').fit(x,[k for _,k in rows])
    definition={'vocabulary':vec.vocabulary_,'classes':list(m.classes_),'coef':m.coef_.round(7).tolist(),'intercept':m.intercept_.round(7).tolist()}
    final=[(s,k) for k,ss in FINAL.items() for s in ss]
    assert not {norm(s).rstrip('.?!') for s,_ in rows+holdout}&{norm(s).rstrip('.?!') for s,_ in final}
    return definition,rows,holdout,final
def main():
    args=argparse.ArgumentParser();args.add_argument('--export',action='store_true');args=args.parse_args()
    definition,rows,holdout,final=train();m=FrozenLogistic(definition)
    if args.export:
        (ROOT/'eagle_teacher/followup_weights.json').write_text(json.dumps({'format':'teacher-multiclass-logistic-v1','models':{'followup_intent':definition}},ensure_ascii=False,separators=(',',':')),encoding='utf-8')
    from eagle_teacher.followup import classify_followup
    examples=[]
    for s,k in final:
        raw,conf=m.classify(s);guarded=classify_followup(s,model=m)
        examples.append({'text':s,'expected':k,'raw':raw,'confidence':round(conf,3),'guarded':guarded})
    report={'training':len(rows),'calibration':len(holdout),'holdout':len(final),'raw_correct':sum(r['raw']==r['expected'] for r in examples),'guarded_correct':sum(r['guarded']==r['expected'] for r in examples),'unsafe_reference':sum(r['expected'] in ('other','ambiguous') and r['guarded'] in ('repeat','why') for r in examples),'cases':examples}
    print(json.dumps({k:v for k,v in report.items() if k!='cases'},ensure_ascii=False))
    for r in examples:
        if r['expected']!=r['guarded']:print('MISS',r)
    if args.export:(ROOT/'training-lab/lesson26_followup_results.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
if __name__=='__main__':main()
