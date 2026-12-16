import { electiveGrades } from '../src/electives.ts'

// The curriculum specifies unit durations, not dates for individual outcomes.
// Allocate complete weeks proportionally; keep every outcome and its original order.
export function buildSchedules(results,topics,dates){
  const groups=new Map()
  for(const g of results){
    if(g.source) continue // Din Öğretimi already has dated workbooks.
    const adab=g.subject==='Adabımuaşeret'
    const key=g.unit??(adab?g.level:g.url)
    const level=adab?'':g.level
    const id=JSON.stringify([g.subject,g.grade,level,g.grades])
    if(!groups.has(id)){
      const middle=g.url.startsWith('/ortaokul-')||g.url.startsWith('/sehrimiz-')
      const grades=g.grades??(g.grade?[g.grade]:electiveGrades(g.subject).filter(n=>middle?n<=8:n>=9))
      const source=g.url.startsWith('https:')?g.url:'https://tymm.meb.gov.tr/ogretim-programlari/ders/'+g.url.split('/')[1]
      groups.set(id,{subject:g.subject,grades,level,source,units:new Map()})
    }
    const {units}=groups.get(id)
    if(!units.has(key)) units.set(key,{...topics.get(key),goals:[]})
    units.get(key).goals.push(`${g.code}. ${g.goal}`)
  }
  const plans=[],texts=new Map()
  function index(s){
    if(!texts.has(s)) texts.set(s,texts.size)
    return texts.get(s)
  }
  for(const {subject,grades,level,source,units} of groups.values()){
    const blocks=[...units.values()]
    const total=blocks.reduce((sum,b)=>sum+b.hours,0)
    if(!grades.length) throw Error(`Sınıf bilgisi eksik: ${subject}`)
    if(!Number.isFinite(total)||total<32) throw Error(`Süre bilgisi eksik: ${subject} ${grades}`)
    const weeks=[]
    const count=subject==='Astronomi ve Uzay Bilimleri'||subject.startsWith('Seçmeli Müzik (')?34:dates.length
    let passed=0
    for(const {topic,hours,goals} of blocks){
      passed+=hours
      const span=Math.round(count*passed/total)-weeks.length
      if(span<1) throw Error(`Haftaya sığmayan ünite: ${subject} ${topic}`)
      for(let i=0;i<span;i++){
        const first=Math.floor(i*goals.length/span)
        const end=Math.max(first+1,Math.floor((i+1)*goals.length/span))
        weeks.push({...dates[weeks.length],topic:index(topic),goal:index(goals.slice(first,end).join('\n')),hours:''})
      }
    }
    // School activities have no new outcome codes.
    for(let i=count;i<dates.length;i++){
      const last=blocks.at(-1)
      weeks.push({...dates[i],topic:index('Okul temelli planlama · '+last.topic),
        goal:index('Pekiştirme önerisi: '+(last.goals.at(i-dates.length)??last.goals[0])),hours:''})
    }
    plans.push({subject,grades,source,variant:level?`Otomatik dağılım · ${level}`:'Otomatik dağılım',weeks})
  }
  return {plans,texts:[...texts.keys()]}
}
