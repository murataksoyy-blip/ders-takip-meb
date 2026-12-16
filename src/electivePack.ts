import { electiveGrades, electives } from './electives.ts'

export const fieldCourses=['Matematik','Fizik','Kimya','Biyoloji','Coğrafya','Tarih','Türk Dili ve Edebiyatı']
export interface TeachingWeek {date:string; until:string}
interface Week extends TeachingWeek {topic:number; goal:number; hours:string}
interface Plan {subject:string; grade:number; variant:string; source:string; weeks:Week[]}
interface Supplement {plans:(Omit<Plan,'grade'> & {grades:number[]})[]; texts:string[]}
export interface ElectiveGoal {
  subject:string; grade:number; grades?:number[]; level?:string; code:string; goal:string; url:string
}
export const planKey = (p:Plan)=>`${p.subject}:${p.grade}`

// Use the same precedence and module names in the offline bundle and GitHub releases.
export function mergeElectives<T extends {plans:Plan[];texts:string[]}>(data:T,supplement:Supplement,schedules:Supplement){
  const plans=[...data.plans],texts=[...data.texts]
  for(const pack of [supplement,schedules]){
    const covered=new Set(plans.map(planKey))
    const offset=texts.length
    texts.push(...pack.texts)
    for(const {grades,weeks,...p} of pack.plans){
      const shifted=weeks.map(w=>({...w,topic:w.topic+offset,goal:w.goal+offset}))
      for(const grade of grades){
        const item={...p,grade,weeks:shifted}
        if(pack===schedules?covered.has(planKey(item)):data.plans.some(v=>planKey(v)===planKey(item)&&v.variant===p.variant)) continue
        plans.push(item)
      }
    }
  }
  const existing=new Set(plans.map(planKey))
  function offer(p:Plan,subject:string,option:string,grade=p.grade){
    if(existing.has(`${subject}:${grade}`)) return
    const variant=`Otomatik dağılım · ${option}`
    plans.push({...p,subject,grade,variant})
  }
  for(const p of [...plans]){
    const module=p.subject.match(/^(Seçmeli Müzik|Oyun ve Oyun Etkinlikleri|Yaşayan Diller ve Lehçeler) \((.+)\)$/)
    if(module) offer(p,module[1],module[2]+p.variant.replace(/^Otomatik dağılım/,''))
    if(p.subject==='İslam Kültür ve Medeniyeti'&&p.grade===12&&p.source?.endsWith('.xlsx')){
      for(const n of [9,10,11]) offer(p,p.subject,'12. sınıf programından uyarlama',n)
    }
    if(p.subject==='İngilizce'&&p.grade>=5&&p.grade<=8&&!p.variant){
      offer(p,'Seçmeli İngilizce','İngilizce')
      offer(p,'Seçmeli Yabancı Dil','İngilizce')
    }
    if(p.subject==='Almanca'&&p.variant==='ÇYDEM') offer(p,'Seçmeli Yabancı Dil','Almanca · ÇYDEM')
    if(p.subject==='İngilizce'&&p.grade>=11) offer(p,'Seçmeli Birinci Yabancı Dil','İngilizce · '+p.variant)
    if(p.grade===12&&['Matematik','Fizik','Kimya','Biyoloji','Coğrafya','Türk Dili ve Edebiyatı','İngilizce',
        'Çağdaş Türk ve Dünya Tarihi','Mantık','Psikoloji','Sosyoloji','Seçmeli Tarih'].includes(p.subject)){
      offer(p,'Hedef Temelli Destek Eğitimi',[p.subject,p.variant.replace(/^Otomatik dağılım( · )?/,'')].filter(Boolean).join(' · '))
    }
  }
  return {...data,plans,texts}
}

export function validElectives(plans:Plan[],goals:ElectiveGoal[],weeks:TeachingWeek[],year:number){
  if(!Array.isArray(weeks)||weeks.length<34||weeks.length>40||!Array.isArray(goals)||goals.length<4300) return false
  let previous=0
  for(const w of weeks){
    if(!w||typeof w.date!=='string'||typeof w.until!=='string') return false
    const day=new Date(w.date),time=day.getTime()
    if(day.getUTCDay()!==1||day.toISOString().slice(0,10)!==w.date||w.date<`${year}-09-01`||w.until>`${year+1}-06-30`||
       new Date(time+4*86400000).toISOString().slice(0,10)!==w.until||time<=previous||previous&&time-previous>28*86400000) return false
    previous=time
  }
  const keys=new Set(plans.map(planKey))
  for(const subject of electives) for(const grade of electiveGrades(subject)){
    if(keys.has(`${subject}:${grade}`)) continue
    const field=subject.replace(/^Seçmeli /,'')
    if(!fieldCourses.includes(field)||!keys.has(`${field}:${grade}`)) return false
  }
  for(const g of goals){
    if(!g||![g.subject,g.code,g.goal,g.url].every(t=>typeof t==='string'&&t.trim())||
       (g.level!==undefined&&typeof g.level!=='string')||
       !/^(?:\/[\w-]+\/unite\/\d+$|https:\/\/(?:mufredat|dogm|antalyaodm|tymm)\.meb\.gov\.tr\/)/.test(g.url)) return false
    const grades=electiveGrades(g.subject)
    if(!grades.length||(g.grade!==0&&!grades.includes(g.grade))||
       (g.grades!==undefined&&(!Array.isArray(g.grades)||!g.grades.length||g.grades.some(n=>!grades.includes(n))))) return false
  }
  return new Set(goals.map(g=>g.subject)).size>=73
}
