// TTKB haftalık ders çizelgeleri: 2026/115 (ortaokul), 2025/5 (Anadolu lisesi).
// Modül düzeyi sınıf değildir. Bu aralıklar filtre önerisidir, elle girişi kısıtlamaz.
const ranges=new Map<string,number[]>()
function add(from:number,to:number,...subjects:string[]){
  const grades=Array.from({length:to-from+1},(_,i)=>from+i)
  for(const subject of subjects) ranges.set(subject,[...(ranges.get(subject)??[]),...grades])
}
add(5,12,"Kur'an-ı Kerim",'Peygamberimizin Hayatı','Seçmeli Temel Dinî Bilgiler','Türk Sosyal Hayatında Aile')
add(5,8,'Yazarlık ve Yazma Becerileri','Yaşayan Diller ve Lehçeler','Seçmeli Yabancı Dil','Seçmeli İngilizce',
  'Şehrimiz','Temel Yaşam Becerileri','Kültür ve Medeniyetimize Yön Verenler','Ahlak ve Vatandaşlık Eğitimi',
  'Görgü Kuralları ve Nezaket','Seçmeli Müzik','Spor ve Fiziki Etkinlikler','Masal ve Destanlarımız','Halk Oyunları',
  ...['Abazaca','Adigece','Arnavutça','Kurmancca','Lazca','Zazaca'].map(s=>`Yaşayan Diller ve Lehçeler (${s})`),
  ...['Bağlama','Genel Müzik Eğitimi','Gitar','Keman','Piyano','Türk Halk Müziği Koro','Ud'].map(s=>`Seçmeli Müzik (${s})`))
add(5,6,'Okuma Becerileri','Robotik Kodlama')
add(5,7,'Afet Bilinci','Proje Tasarımı ve Uygulamaları','Oyun ve Oyun Etkinlikleri',
  ...['Drama','Geleneksel Oyunlar','Satranç','Zekâ Oyunları'].map(s=>`Oyun ve Oyun Etkinlikleri (${s})`))
add(6,7,'Matematik ve Bilim Uygulamaları','Dijital Sanatlar','Geleneksel Sanatlar')
add(6,8,'Çevre Eğitimi ve İklim Değişikliği','Hukuk ve Adalet','Okul Temelli Sosyal Sorumluluk Çalışmaları')
add(7,8,'Düşünme Eğitimi','Yapay Zekâ Uygulamaları','Medya Okuryazarlığı')
add(9,12,'Astronomi ve Uzay Bilimleri','Sosyal Bilim Çalışmaları','Bilişim Teknolojileri ve Yazılım',
  'Proje Tasarımı ve Uygulamaları','Demokrasi ve İnsan Hakları','Seçmeli İkinci Yabancı Dil','Osmanlı Türkçesi',
  'Klasik Ahlak Metinleri','İslam Bilim Tarihi','Türk Kültür ve Medeniyet Tarihi','İslam Kültür ve Medeniyeti',
  'Sanat Eğitimi','Spor Eğitimi')
add(9,10,'Düşünme Eğitimi','Adabımuaşeret')
add(9,11,'Metin Tahlilleri')
add(10,11,'İklim, Çevre ve Yenilikçi Çözümler','Sürdürülebilir Tarım ve Gıda Güvenliği',
  'Ortak Türk Tarihi','Ortak Türk Edebiyatı','Türk Dünyası Coğrafyası')
add(10,12,'Temel Hukuk Bilgisi','Türk Düşünce Tarihi')
add(11,12,'Seçmeli Matematik','Temel Matematik','Seçmeli Fizik','Seçmeli Kimya','Seçmeli Biyoloji',
  'Seçmeli Tarih','Seçmeli Coğrafya','Seçmeli Türk Dili ve Edebiyatı','Seçmeli Birinci Yabancı Dil',
  'Mantık','Psikoloji','Sosyoloji','Matematik Uygulamaları','Fen Bilimleri Uygulamaları',
  'Girişimcilik',"Kur'an-ı Kerim'in Anlam Dünyası")
add(12,12,'Çağdaş Türk ve Dünya Tarihi','Hedef Temelli Destek Eğitimi')

export const electives=[...ranges.keys()].sort((a,b)=>a.localeCompare(b,'tr'))
export const electiveGrades=(subject:string)=>ranges.get(subject)??[]
export const searchKey=(s:string)=>s.toLocaleLowerCase('tr').normalize('NFD').replace(/\p{M}|['’]/gu,'').replace(/ı/g,'i').trim()
const compact=(s:string)=>searchKey(s).replace(/[\s-]+/g,'').replace(/dersi$/,'')
const names=new Map(electives.map(s=>[compact(s),s]))
export const electiveName=(subject:string)=>names.get(compact(subject))??names.get(compact(subject).replace(/^secmeli/,''))
