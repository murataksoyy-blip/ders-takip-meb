// TYMM subject pages are shared by regular courses and 11–12 electives.
export function collectGoals(result,subject,grade,url,html) {
  const section = html.match(/Öğrenme Çıktıları ve Süreç Bileşenleri[\s\S]*?<div[^>]*>([\s\S]*?)<\/div>/i)?.[1]||''
  const text = section.replace(/<br[^>]*>|<\/p>/gi,'\n').replace(/<[^>]+>/g,'')
    .replaceAll('&nbsp;',' ').replaceAll('&gt;','>').replaceAll('&lt;','<').replaceAll('&amp;','&')
  for (const line of text.split('\n')) {
    const clean = line.normalize('NFC').trim().replace(/\s+/g,' ').split(/\s+a\)\s/)[0]
    const match = clean.match(/^((?:TDE|[A-ZÜÖÇĞİŞ]+(?:\.[A-ZÜÖÇĞİŞ]+)*\.)\d+(?:\.[A-ZÜÖÇĞİŞ]*\d+)+)\.?\s+(.{12,})$/u)
    if (!match) continue
    const [,code,goal] = match
    const literature = code.startsWith('TDE')
    if ((!literature && Number(code.match(/\d+/)[0])!==grade) || goal.length>650) continue
    if (!result.some(e=>e.subject===subject&&e.grade===grade&&e.code===code&&(!literature||e.goal===goal)))
      result.push({subject,grade,code,goal,url})
  }
}
