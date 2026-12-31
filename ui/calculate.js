const numerator = (row, d, f, r) => f*row.fit+r*row.readiness+(100-f-r)*Math.max(0,100-5*Math.max(0,row.days-d))
export function compare(rows,p) {
  return rows.map(x=>({id:x.id,score:numerator(x,p.days,p.fit,p.ready)/100})).sort((a,b)=>b.score-a.score)
}
// Both the exercise and the visitor dossier use the independent Python grid.
export function validResult(result,snapshot,expectedRows) {
  const same=(a,b)=>JSON.stringify(a)===JSON.stringify(b)
  if(result?.scenarios!==106641 || !Array.isArray(expectedRows) || expectedRows.length!==41) return false
  if(!same(result.by_day,expectedRows) || !Array.isArray(result.sweep) || result.sweep.length!==41) return false
  const {sources,profile}=snapshot
  if(!same(result.baseline,compare(sources,profile))) return false
  const totals=[0,0,0,0]
  for (const [day,row] of expectedRows.entries()) {
    if(!Array.isArray(row)||row.length!==4||row.some(n=>!Number.isInteger(n)||n<0)||row.reduce((a,b)=>a+b,0)!==2601) return false
    if(!same(result.sweep[day],compare(sources,{...profile,days:day}))) return false
    row.forEach((n,i)=>totals[i]+=n)
  }
  return same(result.totals,totals)
}
export function calculate(snapshot) {
  const rows=snapshot.sources, p=snapshot.profile, by_day=[], sweep=[]
  for(let d=0;d<=40;d++) {
    const counts=[0,0,0,0]
    for(let f=0;f<=50;f++) for(let r=0;r<=50;r++) {
      const values=rows.map(x=>numerator(x,d,f,r)), high=Math.max(...values)
      const winners=values.reduce((a,v,i)=>(v===high&&a.push(i),a),[])
      counts[winners.length===1?winners[0]:3]++
    }
    by_day.push(counts); sweep.push(compare(rows,{...p,days:d}))
  }
  return {baseline:compare(rows,p),by_day,sweep,totals:[0,1,2,3].map(i=>by_day.reduce((n,x)=>n+x[i],0)),scenarios:106641}
}
if(typeof WorkerGlobalScope!=='undefined' && self instanceof WorkerGlobalScope) self.onmessage=e=>{
  try { self.postMessage({result:calculate(e.data)}) } catch { self.postMessage({error:'Calculation failed'}) }
}
