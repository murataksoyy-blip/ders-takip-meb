// Even an unchanged filename can contain a revision. Always download a fresh set.
import { mkdirSync, writeFileSync, mkdtempSync } from 'node:fs'
import { join } from 'node:path'
import { tmpdir } from 'node:os'

const cache=process.argv[2] || mkdtempSync(join(tmpdir(),'meb-'))
mkdirSync(cache,{recursive:true})
console.log('Arşivler:',cache)
const host='https://tymm.meb.gov.tr'
const files=new Map()
let year
async function get(url){
  for(let n=0;;n++){
    try{
      const response=await fetch(url,{signal:AbortSignal.timeout(60000)})
      if(!response.ok) throw Error(`${url}: HTTP ${response.status}`)
      return Buffer.from(await response.arrayBuffer())
    }catch(error){
      if(n===2) throw error
      await new Promise(resolve=>setTimeout(resolve,3000*(n+1)))
    }
  }
}
for(const level of ['temel-egitim','ortaogretim']) {
  const html=(await get(`${host}/taslak-cerceve-planlari/${level}`)).toString()
  const heading=html.match(/<h2[^>]*>\s*(20\d\d)\s*[-–]\s*(20\d\d)\s+Eğitim/i)
  if(!heading || +heading[1]+1!==+heading[2] || (year && year!==heading[1])) throw Error(`Plan yılı tutarsız: ${level}`)
  year=heading[1]
  const before=files.size
  for(const [,name,stamp] of html.matchAll(/href="\/assets\/file\/([a-z0-9_-]+_(20\d\d)\d{4}_\d+_\d+\.(?:zip|rar))"/gi))
    if(stamp===year) files.set(name,`${host}/assets/file/${name}`)
  if(files.size===before) throw Error(`Plan bulunamadı: ${level}`)
}
const dogm='https://dogm.meb.gov.tr'
const list=(await get(`${dogm}/www/cerceve-yillik-planlar/icerik/2257`)).toString()
const count=files.size
for(const [,path,name] of list.matchAll(/href="(\/Programlar\/CerceveYillikPlan\/(?:DKAB|AihlMeslek|KuraniKerim|PeygamberimizinHayati|Arapca|TemelDiniBilgiler)\/(20\d\d-20\d\d[\w-]+\.xlsx))"/gi))
  if(name.startsWith(`${year}-${Number(year)+1}`)) files.set(name,dogm+path)
if(count<30 || files.size-count<40) throw Error(`${year}: MEB arşivleri henüz tamamlanmadı`)
const queue=[...files]
async function download(){
  while(queue.length){
    const [name,url]=queue.shift()
    const bytes=await get(url)
    if(bytes.toString('ascii',0,2)!==(name.endsWith('.rar')?'Ra':'PK')) throw Error('Arşiv açılamadı: '+name)
    writeFileSync(join(cache,name),bytes)
  }
}
await Promise.all([download(),download(),download()])
writeFileSync(join(cache,'sources.json'),JSON.stringify({year:Number(year),files:[...files.keys()]}))
console.log(year,files.size,'dosya indirildi.')
