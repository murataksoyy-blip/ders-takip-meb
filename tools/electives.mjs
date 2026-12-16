// TYMM lists modular electives by level (not by school grade).
import { mkdirSync, readFileSync, writeFileSync, existsSync } from 'node:fs'
import { join } from 'node:path'
import { setTimeout as delay } from 'node:timers/promises'
import { collectGoals } from './field-goals.mjs'
import { buildSchedules } from './elective-schedules.mjs'
import { electiveGrades, electives } from '../src/electives.ts'
import { mergeElectives, validElectives } from '../src/electivePack.ts'

const root=process.argv[2]
const read=name=>JSON.parse(readFileSync(join(root,name+'.json'),'utf8'))
const base=read('framework'),supplement=read('electivePlans')
const programs=read('dt-programs/programs')
const cache=join(root,'tymm-electives')
mkdirSync(cache,{recursive:true})
async function page(path) {
  const file=join(cache,path.replaceAll('/','_')+'.html')
  if(existsSync(file)) return readFileSync(file,'utf8')
  for(let attempt=1;;attempt++){
    await delay(220*attempt)
    try{
      const res=await fetch('https://tymm.meb.gov.tr'+path,{signal:AbortSignal.timeout(20000)})
      if(!res.ok) throw Error(`${path}: ${res.status}`)
      const html=await res.text()
      writeFileSync(file,html)
      return html
    }catch(e){if(attempt>=3) throw e}
  }
}
const slugs=[
  ...['afet-bilinci','ahlak-ve-vatandaslik-egitimi','cevre-egitimi-ve-iklim-degisikligi','dijital-sanatlar',
    'dusunme-egitimi','geleneksel-sanatlar','gorgu-kurallari-ve-nezaket','halk-oyunlari','hukuk-ve-adalet',
    'kultur-ve-medeniyetimize-yon-verenler','masal-ve-destanlarimiz','matematik-ve-bilim-uygulamalari',
    'medya-okuryazarligi','okul-temelli-sosyal-sorumluluk-calismalari','okuma-becerileri',
    'proje-tasarimi-ve-uygulamalari','robotik-kodlama','spor-ve-fiziki-etkinlikler','temel-yasam-becerileri',
    'turk-sosyal-hayatinda-aile','yapay-zeka-uygulamalari','yazarlik-ve-yazma-becerileri'].map(s=>`ortaokul-${s}-dersi`),
  ...['drama','geleneksel-oyunlar','satranc','zeka-oyunlari'].map(s=>`ortaokul-oyun-ve-oyun-etkinlikleri-dersi-${s}`),
  ...['abazaca','adigece','arnavutca','kurmancca','lazca','zazaca'].map(s=>`yasayan-dil-ve-lehceler-dersi-${s}`),
  ...['sehrimiz','astronomi-ve-uzay-bilimleri','cagdas-turk-ve-dunya-tarihi','demokrasi-ve-insan-haklari',
    'iklim-cevre-ve-yenilikci-cozumler','islam-bilim-tarihi','mantik','matematik-uygulamalari','psikoloji',
    'sosyal-bilim-calismalari','sosyoloji','temel-matematik','turk-kultur-ve-medeniyet-tarihi'].map(s=>s+'-dersi')
]
const fields=new Map(Object.entries({
  'matematik-dersi':'Matematik','fizik-dersi':'Fizik','kimya-dersi':'Kimya','biyoloji-dersi':'Biyoloji',
  'cografya-dersi':'Coğrafya','tarih-dersi':'Tarih','turk-dili-ve-edebiyati-dersi':'Türk Dili ve Edebiyatı'
}))
const queue=[...slugs,...fields.keys()]
const collected=new Map()
const topics=new Map()
const clean=text=>text.replace(/<[^>]+>/g,'').replaceAll('&nbsp;',' ').replaceAll('&amp;','&')
  .replaceAll('&quot;','"').replace(/\s+/g,' ').normalize('NFC').trim()
async function collect(slug){
  const program=await page('/ogretim-programlari/ders/'+slug)
  const subject=fields.has(slug)?'Seçmeli '+fields.get(slug):slug==='sehrimiz-dersi'?'Şehrimiz':clean(program.match(/<title>(.+?) Öğretim/)[1])
    .replace(' Dersi','').replace('Yaşayan Dil ve','Yaşayan Diller ve')
  const grades=[...program.matchAll(/href="(\/ogretim-programlari\/[^/"]+\/\d+)"[^>]*class="sinif-card__link">[\s\S]*?class="sinif-card__title">([^<]+)/g)]
  if(!grades.length) throw Error(slug)
  const items=[]
  for(const [,path,title] of grades){
    const grade=Number(title.match(/\d+/)?.[0]||0)
    if(fields.has(slug)&&grade<11) continue
    const list=await page(path)
    let level=''
    for(const [,label,url] of list.matchAll(/unite-duzey-group__title">([^<]+)|href="(\/[^/"]+\/unite\/\d+)"/g)){
      if(label){level=clean(label);continue}
      const unit=await page(url)
      if(fields.has(slug)){
        collectGoals(items,subject,grade,url,unit)
        continue
      }
      const topic=unit.match(/<title>.*?(?:Sınıf|Seçmeli Dersler) (.*?) Teması - /)?.[1]
      const hours=Number(unit.match(/Ders Saati\s*<\/div>\s*<div[^>]*>(\d+)<\/div>/i)?.[1])
      if(!topic) throw Error(`Ünite adı yok: ${url}`)
      topics.set(url,{topic:clean(topic),hours})
      const section=unit.match(/Öğrenme Çıktıları ve Süreç Bileşenleri[\s\S]*?<div[^>]*>([\s\S]*?)<\/div>/i)?.[1]||''
      const text=clean(section.replace(/<br[^>]*>|<\/p>/gi,'\n').replace(/\s*\n+\s*/g,' | ')).replace('ABZ.6.2.D.Sayalım','ABZ.6.2.D. Sayalım')
      const codePattern=/([A-ZÜÖÇĞİŞ]+(?:\.[A-ZÜÖÇĞİŞ]+)*[. ]?\d+(?:\.\d+)+(?:\.[A-ZÜÖÇĞİŞ]+)?)\.?\s+(.+?)(?= \|| [a-zçğıöşü]\)| [A-ZÜÖÇĞİŞ]+[. ]?\d+\.\d+|$)/gu
      for(const [,code,raw] of text.matchAll(codePattern)){
        const goal=raw.replace(/^\|\s*/,'').replace(/ Temaya uygun sesletimi seçerek.*$/,'')
        if(goal.length<10||goal.length>650||items.some(e=>e.code===code&&e.goal===goal&&e.grade===grade)) continue
        items.push({subject,grade,code,goal,url,level})
      }
    }
  }
  if(!items.length) throw Error(`Çıktı yok: ${slug}`)
  collected.set(slug,items)
}
async function run(){while(queue.length) await collect(queue.shift())}
await Promise.all([run(),run(),run()])
// PDF chapters have separate units under one URL. Replace partial web pages
// only for the exact school grades extracted from the language PDFs.
const results=slugs.flatMap(slug=>collected.get(slug))
for(const {subject,grades} of programs){
  if(subject.startsWith('Yaşayan Diller')) {
    for(let i=results.length-1;i>=0;i--) if(results[i].subject===subject&&grades.includes(results[i].grade)) results.splice(i,1)
  }
}
for(const {subject,grades,level,url,units} of programs){
  const range=grades??electiveGrades(subject).filter(n=>n>=9)
  for(const [topic,hours,pairs] of units){
    const unit=JSON.stringify([url,range,level,topic])
    topics.set(unit,{topic,hours})
    for(const [code,goal] of pairs) results.push({subject,grade:range.length===1?range[0]:0,grades:range,code,goal,url,level,unit})
  }
}
// Use only coded outcomes from the published Din Öğretimi workbooks.
for(const {plans,texts} of [base,supplement]){
  for(const p of plans){
    if(!p.source?.endsWith('.xlsx')||p.variant==='İmam hatip'||!["Kur'an-ı Kerim",'Peygamberimizin Hayatı','Seçmeli Temel Dinî Bilgiler'].includes(p.subject)) continue
    for(const w of p.weeks){
      const text=clean(texts[w.goal])
      for(const [,code,goal] of text.matchAll(/((?:KK|PH|TDB)(?:\.\d+){3})\.?\s+(.+?)(?= (?:KK|PH|TDB)\.\d+\.| [a-zçğıöşü]\)|$)/gu)){
        if(goal.length<10||goal.length>650||results.some(g=>g.code===code&&g.source===p.source)) continue
        results.push({subject:p.subject,grade:p.grade??0,grades:p.grades,code,goal,source:p.source,
          url:'https://dogm.meb.gov.tr/www/cerceve-yillik-planlar/icerik/2257',level:p.variant})
      }
    }
  }
}
results.sort((a,b)=>a.subject.localeCompare(b.subject,'tr')||a.grade-b.grade)
const schedules=buildSchedules(results,topics,base.teachingWeeks)
// The field courses already have dated workbooks; only refresh their catalogue.
const fieldGoals=[...fields.keys()].flatMap(slug=>collected.get(slug))
if(fieldGoals.length<364||new Set(fieldGoals.map(g=>g.subject+':'+g.grade)).size<13)
  throw Error('Seçmeli alan derslerinin kazanımları eksik.')
results.push(...fieldGoals)
for(const g of results) delete g.unit
const data=mergeElectives(base,supplement,schedules)
if(schedules.plans.length<200||!validElectives(data.plans,results,base.teachingWeeks,Number(base.year.slice(0,4))))
  throw Error('Seçmeli ders, sınıf, modül, hafta veya kazanım eksik.')
const seen=new Set()
for(const p of data.plans){
  const id=JSON.stringify([p.subject,p.grade,p.variant])
  if(seen.has(id)||p.weeks.some(w=>!data.texts[w.goal]?.trim()||!data.texts[w.topic]?.trim())) throw Error(`Geçersiz plan: ${id}`)
  seen.add(id)
}
const coverage=electives.map(subject=>{
  const grades=electiveGrades(subject)
  const options=grades.map(grade=>{
    const direct=data.plans.filter(p=>p.subject===subject&&p.grade===grade)
    return direct.length?direct:data.plans.filter(p=>p.subject===subject.replace(/^Seçmeli /,'')&&p.grade===grade)
  })
  const coded=grades.filter(n=>results.some(g=>g.subject===subject&&(g.grade?g.grade===n:
    g.grades?g.grades.includes(n):g.url.startsWith('/ortaokul-')||g.url.startsWith('/sehrimiz-')?n<=8:n>=9)))
  const pool=!coded.length?'Plan ve modül metinleri':coded.length===grades.length?'Kodlu kazanımlar':'Kodlu kazanımlar ve plan metinleri'
  const kinds=new Set(options.flat().map(p=>p.variant.startsWith('Otomatik dağılım')?'Öneri':'Tarihli plan'))
  return `| ${subject} | ${grades.join(', ')} | ${[...kinds].sort().join(' / ')} | ${pool} |`
})
const pairs=electives.reduce((n,s)=>n+electiveGrades(s).length,0)
if(coverage.length<87||pairs<291) throw Error('Seçmeli ders listesi eksik.')
const summary=`${coverage.length} seçenek · ${pairs} ders–sınıf eşleşmesi · ${results.length} kodlu kazanım`
console.log(summary,data.plans.length,'toplam plan')
writeFileSync(join(root,'electives.md'),[
  `# ${base.year} seçmeli dersleri`,'',summary,'',
  'Öneri: Öğretim programından otomatik dağılım veya başka bir planın uyarlaması. Ayrı kod bulunmayan sınıflarda havuz, planın kazanım metinlerini gösterir.','',
  '| Ders veya modül | Sınıflar | Haftalar | Kazanım havuzu |','|---|---|---|---|',...coverage,''
].join('\n'))
for(const [name,value] of Object.entries({electiveGoals:results,electiveSchedule:schedules,complete:{...data,electiveGoals:results}}))
  writeFileSync(join(root,name+'.json'),JSON.stringify(value))
