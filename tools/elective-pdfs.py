"""Extract supplementary electives from MEB PDFs; run before electives.mjs.

Python 3 + requests + pypdf. Cache the downloads and their original URLs.
The page ranges exclude sample diagrams that repeat the first outcome.
"""
import json, logging, os, re, sys, unicodedata
from pathlib import Path
import requests, pypdf
from urllib3.util.retry import Retry

root = Path(sys.argv[1])/'dt-programs' if len(sys.argv)>1 else Path(os.environ['TEMP'])/'opencode/dt-programs'
root.mkdir(parents=True, exist_ok=True)
session = requests.Session()
session.mount('https://', requests.adapters.HTTPAdapter(max_retries=Retry(
    total=3, backoff_factor=2, status_forcelist=[429,500,502,503,504])))
logging.disable(logging.WARNING)
direct = {
    'tarih':'https://antalyaodm.meb.gov.tr/meb_iys_dosyalar/2024_10/16134353_secmeli_tarih.pdf',
    'adab':'https://mufredat.meb.gov.tr/Dosyalar/2025429151252408-adab%C4%B1muaseret.pdf',
}
programs = []

def pages(pid):
    path = root / f'{pid}.txt'
    if not path.exists():
        pdf = path.with_suffix('.pdf')
        if not pdf.exists():
            url = direct.get(pid)
            if not url:
                base = 'https://mufredat.meb.gov.tr/'
                detail = session.get(f'{base}ProgramDetay.aspx?PID={pid}',timeout=30)
                detail.raise_for_status()
                html = detail.content.decode()
                url = base + re.search('href="(Dosyalar/[^"]+)" download',html)[1]
            res = session.get(url,timeout=60)
            res.raise_for_status()
            assert res.content.startswith(b'%PDF')
            pdf.write_bytes(res.content)
            path.with_suffix('.url').write_text(res.url)
        path.write_text('\f'.join(unicodedata.normalize('NFC',p.extract_text()).replace('\xad','')
                                 for p in pypdf.PdfReader(pdf).pages),encoding='utf8')
    return path.read_text(encoding='utf8').split('\f')

def clean(s):
    return ' '.join(re.sub(r'(\w)- *\n *([a-zçöüşığ])',r'\1\2',s).split())

def title(s):
    s = clean(s)
    return s[0]+s[1:].replace('I','ı').replace('İ','i').lower()

def add(pid,subject,units,level='',grades=None):
    url = (root/f'{pid}.url').read_text().strip()
    assert units and all(t and h and pairs for t,h,pairs in units), (subject,level,[(t,h,len(g)) for t,h,g in units])
    for t,h,pairs in units:
        for c,g in pairs:
            assert c and 5<len(g)<600 and '|' not in g,(pid,c,g)
    programs.append(dict(subject=subject,level=level,grades=grades,url=url,units=units))

def numbered(text,depth):
    lines = text.splitlines()
    pattern = re.compile(r'^ *((?:\d+\.[ \t]*){'+str(depth)+r'})([^\d].*)')
    for i,line in enumerate(lines):
        m = pattern.match(line.strip())
        if not m or m[2].isupper() or m[2].strip().startswith((',',')')): continue
        code = m[1].replace(' ','').strip('.')
        goal = m[2].strip()
        for more in lines[i+1:i+4]:
            if goal.endswith('.') or not re.match('[a-zçöüşığ](?!\\))|Türklere',more.strip()): break
            goal = clean(goal+'\n'+more)
        yield code,clean(goal)

def split(rows,names,hours,counts):
    assert len(rows)==sum(counts), (names,len(rows),counts)
    result = []
    start = 0
    for topic,h,c in zip(names.split('|'),hours,counts,strict=True):
        result.append((topic,h,rows[start:start+c]))
        start += c
    return result

adab = pages('adab')
table = re.findall(r' (\d)\. ([A-ZİŞÜĞÇÖ ,]+ ADABIMUAŞERET) (\d+) (\d+) \d+',clean(adab[12]))
assert len(table)==7 and sum(int(h) for _,_,_,h in table)==36
rows = list(numbered('\n'.join(adab[14:]),2))
for n,name,count,hours in table:
    pairs = [(c,g) for c,g in rows if c.startswith(n+'.')]
    assert len(pairs)==int(count)
    topic = n+'. Ünite: '+' '.join('ve' if word=='VE' else title(word) for word in name.split())
    add('adab','Adabımuaşeret',[(topic,int(hours),pairs)],topic)

for pid,page,depth,subject,topics,hours,counts in [
    (1203,14,2,'Ortak Türk Tarihi','Dünya Tarihi Çerçevesinde Türk Dünyası|Hun İmparatorlukları ve Sonraki Türk Devletleri|Türk Kağanlıkları|İlk Türk İslam Devletleri|Türk-Moğol Devletleri|Türk Dünyası (XIII-XV. Yüzyıllar)|Türk Dünyasının Ortak Manevi ve Kültürel Mirasları',[10,12,12,12,8,12,6],[8,11,10,10,7,6,4]),
    (1204,12,3,'Ortak Türk Edebiyatı','Sözlü Edebiyat|Yazılı Edebiyat|Batı Türkleri Edebiyatı|İdil-Ural Türkleri Edebiyatı|Kafkasya Türkleri Edebiyatı|Orta Asya Türkleri Edebiyatı|Sibirya Türkleri Edebiyatı',[4,10,16,8,12,18,4],[1,2,5,3,4,6,4]),
    (1205,12,3,'Türk Dünyası Coğrafyası','Eski Türklerde Coğrafi Düşünce ve Anlayışlar|Eski Türklerde Coğrafi Terimler|Muhtelif Dönemlere Ait Kaynaklarda Türk Dünyası|Türk Dünyası ve Büyük İpek Yolu|Türk Dünyasının Kutlu Coğrafyası|Türk Dünyasının Genel Coğrafi Özellikleri|Türk Devletleri|Türk Toplulukları|Türk Dünyasında Bütünleşme',[4,4,4,6,6,8,20,10,10],[2,2,3,3,3,1,1,1,1]),
    (1292,21,2,'Düşünme Eğitimi','Düşünme ve Öz Etkililik|Akıl Yürütme ve Argümantasyon|Veri Organizasyonu ve Açıklama|Problem Çözme ve Karar Verme|Eleştirel Düşünme ve Öz Eleştiri',[10,20,12,10,20],[3,5,3,2,5]),
    (1305,16,2,'Sürdürülebilir Tarım ve Gıda Güvenliği','Üretimden Tüketime Tarım|Sürdürülebilir Tarım|Gıda Güvenliği ve Değer Zinciri Yönetimi|Gıda Güvencesi',[10,26,20,16],[2,4,4,3]),
    (1306,19,2,'Temel Hukuk Bilgisi','Haklarımızı, Borçlarımızı ve Yükümlülüklerimizi Biliyor muyuz?|Haklarımızı Koruyabiliyor muyuz?|Farazi Dava Uygulamasına Sen de Katılır mısın?',[18,26,28],[11,14,10]),
    (1308,15,3,'Türk Düşünce Tarihi','İslam Öncesi Türk Düşüncesi|İlk Dönem Türk-İslam Düşüncesi|Osmanlı Dönemi Türk Düşüncesi|Cumhuriyet Dönemi Türk Düşüncesi',[21,15,21,15],[7,5,7,5]),
    (1354,16,2,'Girişimcilik','Girişimcilik|Girişimci (Müteşebbis)|İşletme ve İşletme Türleri|Proje Geliştirme|Girişimcilikteki Gelişmeler ve Girişimcilere Öneriler',[20,10,6,17,19],[9,5,4,7,12]),
    (1361,15,2,'Proje Tasarımı ve Uygulamaları','Bilim, Mühendislik ve Modelleme|Proje Tasarımı ve Uygulama Yöntemi',[18,54],[3,6]),
    (1362,14,3,'Türk Sosyal Hayatında Aile','Toplumsal Bir Kurum Olarak Aile|Tarihsel Süreçte Türk Aile Yapısı|Türk Aile Yapısındaki Değişim ve Dönüşüm|Türk Aile Yapısının Karşılaştığı Güncel Sorunlar',[18,22,14,18],[6,13,7,6])
]:
    rows = list(numbered('\n'.join(pages(pid)[page-1:]),depth))
    add(pid,subject,split(rows,topics,hours,counts))

for pid,page,subject,topics,hours,counts in [
    (1300,16,'Klasik Ahlak Metinleri','Ahlakın Doğası|Ahlak, Akıl, Mutluluk ve Huzur|Bilgi Alanlarının Ahlakla İlişkisi|Ahlak ve Erdem|Ahlakın Toplumsal Boyutları|Ahlak ve Eğitim',[10,26]*3,[2,3]*3),
    (1357,17,'Metin Tahlilleri','Eleştirel Okuma|Metin Tahlili Aşamaları|Edebî Metinlerin Tahlili|Bilgilendirici Metinlerin Tahlili',[36]*4,[3,4,5,3]),
    (1358,13,"Kur'an-ı Kerim'in Anlam Dünyası",'Kur’an-ı Kerim’i Tanımaya Giriş|Temel Konularıyla Kur’an-ı Kerim|Kur’an-ı Kerim’e Göre Erdemli İnsan|Kur’an-ı Kerim’de İnsanın Bireysel ve Toplumsal Sorumlulukları|Kur’an-ı Kerim’i Tanıma|Ana Hatlarıyla Kur’an-ı Kerim’de Geçen Konular|Kur’an-ı Kerim’de İyi İnsanın Bazı Özellikleri|Kur’an-ı Kerim’de Evrensel Değerler',[20,17,17,18]*2,[6,8,8,8]*2)
]:
    rows = list(numbered('\n'.join(pages(pid)[page-1:]),3 if pid==1358 else 2))
    units = split(rows,topics,hours,counts)
    size = 4 if pid==1358 else 2
    for n in range(0,len(units),size):
        add(pid,subject,units[n:n+size],f'{n//size+1}. Düzey')

rows = list(numbered('\n'.join(pages(1294)[18:]),4))
for n in [1,2]:
    for last,name in [(4,'Bilimin Serüveni'),(5,'Günlük Hayatta Bilim')]:
        units = [(t,h,[(c,g) for c,g in rows if c.startswith(f'{n}.{i}.')])
                 for i,t,h in zip([1,2,3,last],['Bilim ve Teknoloji','Sistemler','Enerji',name],
                                  [20,16,16,20] if n==1 else [18,18,16,20])]
        add(1294,'Fen Bilimleri Uygulamaları',units,f'{n}. Düzey · {name}')

text = '\n'.join(pages(791)[17:])
rows = list(numbered(text,4))
for grade in [10,11,12]:
    units = []
    for u,h in enumerate([4,6,8,8,38,8] if grade==10 else [6,6,10,10,32,8],1):
        heading = re.search(rf'^{grade}\.{u}\. *([A-ZÜİÇŞĞÖ].+)',text,re.M)
        units.append((title(heading[1]) if heading else 'Türkçe Kelimelerin Okunuşu',h,
                      [(c,g) for c,g in rows if c.startswith(f'{grade}.{u}.')]))
    add(791,'Osmanlı Türkçesi',units,f'{grade-9}. Düzey',[9,10] if grade==10 else [grade])

p = pages(1663)
rows = list(numbered('\n'.join(p[17:]).replace('1.4  Bir değişkeni','1.4. Bir değişkeni'),2))
starts = [i for i,(c,g) in enumerate(rows) if c=='1.1']+[len(rows)]
table = re.findall(r'(\d+)\. Ünite: (.*?) \d+ (\d+) \d+',clean('\n'.join(p[14:16])))
for i,name in enumerate(['Programlamaya Giriş ve Algoritma','Robotik Kodlama','Mobil Uygulama Geliştirme',
                         'Java','C++','C#','Dart','PHP','JavaScript','Python','Yapay Zekâ Uygulamaları']):
    part = rows[starts[i]:starts[i+1]]
    units = []
    while table and (not units or table[0][0]!='1'):
        u,t,h = table.pop(0)
        units.append((t,int(h),[(c,g) for c,g in part if c.startswith(u+'.')]))
    assert sum(h for t,h,g in units)==72, (name,units and [t for t,h,g in units])
    add(1663,'Bilişim Teknolojileri ve Yazılım',units,name)

# Music: two-period tables in the curriculum, in chapter (not table) order.
music = [
    ('Bağlama',[[22,46],[36,32],[36,32],[34,34]]),
    ('Genel Müzik Eğitimi',[[36,32]]*4),
    ('Gitar',[[8,16,20,24],[10,10,24,24],[24,24,20],[16,20,18,14]]),
    ('Keman',[[8,4,28,28],[12,28,28],[12,28,28],[12,28,28]]),
    ('Piyano',[[12,6,50],[10,32,26],[10,32,26],[10,32,26]]),
    ('Ud',[[14,22,16,16],[16,26,26],[16,26,26],[16,26,26]]),
    ('Türk Halk Müziği Koro',[[12,8,48],[24,20,24],[16,16,16,20],[4,10,14,20,20]])
]
def skills(text,pattern):
    result = {}
    for m in re.finditer(pattern,text):
        code = m[1]
        block = text[m.end():].splitlines()
        for length in range(1,4):
            g = clean('\n'.join(block[:length]))
            if g.endswith(('me','ma','me.','ma.')):
                result[code] = g
                break
    return list(result.items())

for pid,(name,levels) in enumerate(music,2356):
    text = '\n'.join(pages(pid)[11:])
    rows = skills(text,r'(SM[A-ZÜÖÇĞİŞ]+\.(?:\d|[IV]+)\.\d\.\d+)\.? +(?=[A-ZÇŞİÖÜĞ0-9])')
    headings = re.findall(r'(?m)^ *\d+\. *TEMA *: *(.+)',text)[-sum(map(len,levels)):]
    for n,hours in enumerate(levels,1):
        prefix = ['I','II','III','IV'][n-1] if pid==2362 else str(n)
        units = []
        for i,h in enumerate(hours,1):
            topic = re.sub(r' \d+ *$','',headings.pop(0))
            if pid==2358:
                topic = {(2,3):'GİTARDA BARE ÇALIŞMALARI',(2,4):'RE MAJÖR-Sİ MİNÖR VE LA MAJÖR-FA# MİNÖR TONLARI',
                         (3,1):'Mİ MAJÖR-DO# MİNÖR VE Sİ MAJÖR-SOL# MİNÖR TONLARI',
                         (3,3):'ÇARGÂH, BUSELİK, KÜRDİ MAKAMI',(4,3):'GİTARDA SÜSLEME VE ARMONİK (FLAJÖLE) TEKNİKLERİ'}.get((n,i),topic)
            if pid==2359 and n==1 and i==2: topic='YAYIN TELLER ÜZERİNDEKİ İLK KULLANIMI VE YAY TEKNİKLERİ'
            units.append((title(topic),h,[(c,g) for c,g in rows if c.split('.')[1:3]==[prefix,str(i)]]))
        add(pid,f'Seçmeli Müzik ({name})',units,f'{n}. Düzey',[5,6,7,8])
    assert len(rows)==[21,36,51,63,38,32,37][pid-2356],name

for pid,lang,grades,hours in [(2371,'Adigece',[5,8],[18,16,18,16]),(2373,'Kurmancca',[5,8],[16,18,16,18]),
                              (2375,'Zazaca',[6,7],[16,18,18,16])]:
    text = '\n'.join(pages(pid)[25 if pid==2373 else 24:])
    headings = re.findall(r'(?m)^\d\. TEMA: ([^(\n]+)',text)
    rows = skills(text.replace('ADG.5. 3.K.','ADG.5.3.K.'),r'((?:ADG|KUR|ZAZ)\.\d\.\d\.[A-ZÖŞ]+)\.? *(?=[“”"])')
    for grade in grades:
        units = [(title(headings[(grade-5)*4+i]),h,[(c,g) for c,g in rows if f'.{grade}.{i+1}.' in c])
                 for i,h in enumerate(hours)]
        assert all(len(pairs)==7 for t,h,pairs in units)
        add(pid,f'Yaşayan Diller ve Lehçeler ({lang})',units,'',[grade])

# A local MEB assessment table for 12th-grade elective history revisits grades 9–12.
text = re.sub(r' *\n(?=eder\.|ilişkilendirir\.|açısından analiz eder\.)',' ','\n'.join(pages('tarih')))
rows = [(c,clean(re.sub(r'(?: +\d+)+ *$','',g))) for c,g in re.findall(r'((?:9|1[012])\.\d+\.\d+)\. *(.+)',text)]
units = []
for n in range(9,13):
    part = [(c,g) for c,g in rows if c.startswith(f'{n}.')]
    units.append((f'Tarih · {n}. sınıf konularını pekiştirme',len(part),part))
add('tarih','Seçmeli Tarih',units,'Akademik Tarih · Antalya ÖDM 2024',[12])

# Use the numbered competency statements, not examples or grammar notes.
for i,level in enumerate(['A1.1','A1.2']):
    units = []
    for j,p in enumerate(pages(333)[26+8*i:34+8*i],1):
        topic = re.search(r'Themenkreis *\d+ *: *(.+)',p)[1].strip()
        parts = re.split(r'\b(HÖREN|SPRECHEN|LESEN|SCHREIBEN)\b',p)
        rows = []
        for skill,section in zip(parts[1::2],parts[2::2]):
            for num,g in re.findall(r'(?m)^ *(\d+)\. +([A-Z][^.!?]{5,400}\.) *(?:$)',section):
                rows.append((f'{level}.{j}.{skill[:2]}{num}',clean(g)))
        units.append((topic,9,rows))
    add(333,'Seçmeli İkinci Yabancı Dil',units,'Almanca '+level)

def module_rows(text,pattern):
    lines = text.splitlines()
    for i,line in enumerate(lines):
        m = re.match(pattern,line.strip())
        if not m: continue
        field,mod,unit,n,g = m.groups()
        if g.startswith((',',')')): continue
        for more in lines[i+1:i+4]:
            if g.endswith('.') or not re.match(r'^[a-zçöşıüğ](?!\))|^\(grupçuk',more.strip()): break
            g = clean(g+'\n'+more.strip())
        yield (field,int(mod),int(unit)),(f'{field}.{mod}.{unit}.{n}',clean(g))

p = pages(1404)
rows = list(module_rows('\n'.join(p[16:]),r'\((BS|TS)\) *(\d+)\.(\d+)\.(\d+)\. *(.+)'))
names = re.findall(r'(?m)^MODÜL \d+: (.+)','\n'.join(p[16:]))
table = re.findall(r'(?m)^Ünite (\d+): (.+?) +\d+ +(\d+) +\d+ *$','\n'.join(p[:16]))
for i,name in enumerate(names):
    units = []
    while table and (not units or table[0][0]!='1'):
        u,t,h = table.pop(0)
        key = ('BS',i+1,int(u)) if i<15 else ('TS',i-14,int(u))
        units.append((title(t),int(h),[pair for k,pair in rows if k==key]))
    add(1404,'Spor Eğitimi',units,title(name))

p = pages(1424)
rows = list(module_rows('\n'.join(p[22:]).replace('MA5.8.18.','MA.5.8.18.'),r'([A-Z]+)[. ]+(\d+)[. ]+(\d+)[. ]+(\d+)(?:\. *| +)(.+)'))
names = re.findall(r'\d+\. Modül: (.+)',p[19])
table = re.split(r'TOPLAM +\d+ +72 +100','\n'.join(p[11:19]))
for i,block in enumerate(table[:-1]):
    # The table places Theatre before the last two traditional arts modules.
    position = {21:23,23:21}.get(i,i)
    field,start = next((k,s) for k,s in [('MEA',26),('SSA',23),('GTSA',17),('GSA',13),('MA',0)] if position>=s)
    match = re.search(r'(\d+)\. MODÜL ÜNİTE',block)
    mod = int(match[1]) if match else 1
    name = names[start+mod-1]
    units = [(clean(t),int(h),[pair for k,pair in rows if k==(field,mod,int(u))])
             for u,t,h in re.findall(r'(\d+)\. *ÜNİTE (.+?) \d+ (\d+) \d+',clean(block).replace('Çalış- maları','Çalışmaları'))]
    assert sum(h for t,h,g in units)==72,name
    add(1424,'Sanat Eğitimi',units,name)

(root/'programs.json').write_text(json.dumps(programs,ensure_ascii=False),encoding='utf8')
print(len(programs),'program')
