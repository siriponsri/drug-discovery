const $ = s => document.querySelector(s)
const theme=$('#theme')
function setTheme(mode){
  document.documentElement.dataset.theme=mode
  theme.textContent=mode==='dark'?'Light':'Dark'
}
setTheme(localStorage.deskTheme||'light')
theme.addEventListener('click',()=>setTheme(localStorage.deskTheme=document.documentElement.dataset.theme==='dark'?'light':'dark'))
const visitor=document.documentElement.dataset.mode==='visitor'
const main = $('#main'), nav = $('nav')
const esc = v => String(v ?? '').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;').replaceAll("'","&#39;")
let lang = localStorage.deskLanguage || 'th'
const t = (th,en) => lang==='th'?th:en
const views = ['Discover','Evaluate','Decide','Execute','Learn']
const paths=['M4 4h16v16H4z M8 9h8M8 14h5','M3 19h18M5 15V9m7 6V4m7 11v-4','M3 12l6 6L21 5','M6 4l13 8L6 20z','M4 3h12l4 4v14H4z M8 11h8M8 16h8']
let user, s, page=0, selected='A', step=0, draft={}, busy=false, timer, past, alertTimer
const profile=()=>s.profiles.at(-1), decision=()=>s.decisions.at(-1), plan=()=>s.plans.at(-1)
const active=()=>['Queued','Running','Cancel requested'].includes(plan()?.state)
const reader=()=>user.role==='Reader'
const title = (h,b) => `<div class="top"><div><h1>${h.split(' ')[0]} <em>${h.split(' ').slice(1).join(' ')}</em></h1><p class="sub">${b}</p></div></div>`
const btn=(label,action,cls='',off=false)=>`<button type="button" class="${cls}" data-action="${action}" ${off?'disabled':''}>${label}</button>`
const submit=(label,off=false)=>`<button class="primary" ${off?'disabled':''}>${label}</button>`
const dl=items=>`<dl>${items.map(([a,b])=>`<div><dt>${a}</dt><dd>${esc(b)}</dd></div>`).join('')}</dl>`
const note=(heading,body)=>`<section><h2>${heading}</h2><p>${body}</p></section>`
function preset(name,label,value){
 if(name!=='reason')return `<label>${label}<textarea readonly name="${name}" rows="2">${esc(value)}</textarea></label>`
 const options=page===4?[t('ตรวจหลักฐานที่ยังขาดก่อนจัดสรรเวลา','Verify missing evidence before allocating time'),t('ทบทวนอีกครั้งเมื่อกำลังคนเปลี่ยน','Revisit when capacity changes')]:page===3?[t('แก้สมมติฐานก่อนอนุมัติ','Revisit assumptions before approval'),t('ตรวจสอบขอบเขตใหม่','Recheck scope')]:[t('ต้องตรวจสิทธิ์การเข้าถึงเพิ่มเติม','Access rights still need review'),t('จัดสรรเวลาตามทรัพยากรของทีม','Match the work to available capacity'),t('หลักฐานไม่เพียงพอ','Evidence is insufficient')]
 return `<label>${label}<select required name="reason"><option value="">${t('เลือกเหตุผลสมมติ','Choose a sample reason')}</option>${options.map(v=>`<option>${v}</option>`).join('')}</select></label>`
}
const field=(name,label,value,max=300)=>visitor?preset(name,label,value):`<label>${label}<textarea rows="2" required name="${name}" minlength="${name==='need'||name==='reason'?3:2}" maxlength="${max}">${esc(value)}</textarea></label>`
const number=(name,label,value,max)=>`<label>${label}<input type="number" required min="0" max="${max}" name="${name}" value="${value}"></label>`
const date=v=>new Date(v).toLocaleString('en-GB')
const rankText=rows=>rows.map(x=>x.id+' '+x.score.toFixed(2)).join(', ')
const grid=(left,right)=>`<div class="grid"><div class="sheet stack">${left}</div><aside class="stack">${right}</aside></div>`
const defaults=()=>({goal:'portfolio',need:t('เลือกโครงการยาที่ควรศึกษาก่อน','Prioritize a small-molecule evidence review'),beneficiary:t('ทีมวางแผนวิจัยยา','Portfolio planning team'),fact:t('มีทีมทบทวนหลักฐานหนึ่งทีม','One analyst team is available'),disputed:t('สองฝ่ายแจ้งขอบเขตสิทธิ์โครงการ A ต่างกัน','Two teams disagree on rights for A'),unknown:t('ยังไม่ทราบสิทธิ์เข้าถึงแฟ้มของคู่ค้า','Partner file access has not been established'),days:12,fit:40,ready:30})
function message(v=''){
  clearTimeout(alertTimer)
  $('#alert').textContent=v
  if(v) alertTimer=setTimeout(()=>message(),8000)
}
async function api(path,body){
  if(visitor)return (await import('./sandbox.js')).sandbox(path,body)
  let res=await fetch('/api/'+path,body?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}:{})
  let data=await res.json()
  if(res.status===401){location.reload(); throw Error('Sign in again')}
  if(!res.ok)throw Error(data.detail||'Request failed')
  return data
}
const fixture=()=>s.sources.map(x=>[x.fit,x.readiness,x.days])
function curves(p,rows){
 return Array.from({length:41},(_,d)=>fixture().map(([f,r,n],i)=>rows?
   rows[d].find(x=>x.id==='ABC'[i]).score:
   (p.fit*f+p.ready*r+(100-p.fit-p.ready)*Math.max(0,100-5*Math.max(0,n-d)))/100))
}
function atlas(p,rows=null){
 const data=curves(p,rows)
 const day=p.days
 const x=d=>52+d*16.1, y=n=>253-n*2.15
 const colors=['#d7b29c','#f8fbff','#a8b4ff']
 const tick=[0,10,20,30,40]
 const scores=data[day]
 const leader=scores.map((n,i)=>n===Math.max(...scores)?'ABC'[i]:'').filter(Boolean).join(' + ')
 const chart=`<svg viewBox="-40 -5 797 325" role="img" aria-label="${t('คะแนนตามจำนวนวันที่มี','Priority scores by available day')}">
 <g fill="#ccd4e4" font-size="19">
 ${[0,25,50,75,100].map(n=>`<path d="M52 ${y(n)}H696" stroke="#465064" stroke-width="1"/><text x="40" y="${y(n)+6}" text-anchor="end">${n}</text>`).join('')}
 ${tick.map(d=>`<text x="${x(d)}" y="282" text-anchor="middle">${d}</text>`).join('')}</g>
 ${data.map((r,d)=>`<path d="M${x(d)} ${y(Math.min(...r))}V${y(Math.max(...r))}" stroke="#66738c" stroke-width="1.4"/>`).join('')}
 ${colors.map((color,i)=>`<polyline points="${data.map((values,d)=>x(d)+','+y(values[i])).join(' ')}" stroke="${color}" stroke-width="4" stroke-linejoin="round" stroke-dasharray="${['none','12 5','3 5'][i]}" fill="none"/>`).join('')}
 <path d="M${x(day)} 19V254" stroke="#fff" stroke-opacity=".8" stroke-width="2"/>
 ${scores.map((n,i)=>`<circle cx="${x(day)}" cy="${y(n)}" r="7" stroke="${colors[i]}" stroke-width="4" fill="#131b27"/>`).join('')}</svg>`
 return `<div class="atlas-head"><div><h2>${rows?'Study results':'Scenario preview'}</h2><p>${t('คะแนนตามจำนวนวันทำงาน','Priority score by analyst days')}</p></div><div class="leadtext">${t('อันดับแรก','In front')} <b>${leader}</b></div></div>
 <div class="plot">${chart}</div><div class="key">${scores.map((n,i)=>`<span><svg width="30" height="12" aria-hidden="true"><path d="M0 6H30" stroke="${colors[i]}" stroke-width="3" stroke-dasharray="${['none','10 4','3 4'][i]}"/></svg> ${'ABC'[i]} <b>${n.toFixed(2)}</b></span>`).join('')}</div>`
}
function instrument(p,rows=null){
 return `<figure class="instrument"><div id="plot">${atlas(p,rows)}</div><label><span class="row"><span>${t('เวลาที่มี','Available time')}</span><output id="dayval">${p.days} ${t('วัน','days')}</output></span><input id="dayslide" type="range" min="0" max="40" value="${p.days}"></label>
 <figcaption>${rows?t('อ่านจากผลที่บันทึกไว้','From saved output'):t('ทดลองปรับค่าได้โดยไม่แก้ข้อมูลที่บันทึก','Explore without changing saved inputs')}</figcaption></figure>`
}
function slide(){
 const d=Number($('#dayslide').value)
 const p=user.scope&&page===4?s.plans.find(x=>x.version===Number($('#past').value)):null
 const inputs=p?.spec.snapshot.profile||(user.scope&&profile())||defaults()
 $('#plot').innerHTML=atlas({...inputs,days:d},p?.result?.sweep)
 $('#dayval').textContent=d+t(' วัน',' days')
}
function signIn(){
  nav.innerHTML=''
  main.innerHTML=`<div class="login"><div class="stack"><h1>Research <em>portfolio</em></h1><p>${t('เปรียบเทียบหลักฐาน แล้วดูว่าเวลาที่มีส่งผลต่ออันดับอย่างไร','Compare evidence for three projects and see how analyst availability changes the choice.')}</p>
  <figure class="art"><img src="/ui/illustration.svg" alt="Researcher placing a marker on a decision board" width="600" height="450"></figure></div>
  <form id="login" class="sheet stack"><h2>Workspace access</h2><p class="sub">${t('ข้อมูลสมมติสำหรับการทดสอบเท่านั้น','Synthetic evaluation workspace only')}</p>
  <label>${t('บัญชี','Account')}<select name="account"><option value="lead">North / Portfolio lead</option><option value="reader">North / Reader</option><option value="other">North / Archive lead</option><option value="south">South / Portfolio lead</option></select></label>
  ${user.demo?'<input name="key" type="hidden" value=""><p>Demo mode</p>':`<label>${t('รหัสเข้าใช้ในเครื่อง','Local access key')}<input type="password" name="key" autocomplete="current-password" required></label>`}
  ${submit(t('เปิดพื้นที่ทำงาน','Open workspace'))}</form></div>`
}
function discover(){
  const p=profile(), d={...defaults(),...p,...draft}
  const labels=[t('เป้าหมาย','Purpose'),t('หลักฐาน','Evidence'),t('ยืนยัน','Confirm')]
  const body=[
    `<label>${t('เป้าหมายหลักของการทบทวน','Review objective')}<select name="goal">${[['portfolio',t('จัดลำดับโครงการ','Prioritize projects')],['access',t('ตรวจช่องว่างด้านสิทธิ์','Resolve access gaps')],['capacity',t('จัดสรรเวลาที่จำกัด','Allocate limited time')]].map(([k,v])=>`<option value="${k}" ${d.goal===k?'selected':''}>${v}</option>`).join('')}</select></label><p class="sub">${t('เป้าหมายกำหนดข้อเสนอและน้ำหนักตั้งต้น ปรับน้ำหนักได้ก่อนยืนยัน','The objective sets proposals and initial weights. Review them before confirming.')}</p>`+field('need',t('ทีมต้องตัดสินใจเรื่องอะไร','What decision is needed?'),d.need)+field('beneficiary',t('ใครจะใช้ผลนี้','Who will use the result?'),d.beneficiary,120),
    field('fact',t('ข้อเท็จจริงที่ยืนยันได้','Reported fact'),d.fact)+field('disputed',t('ข้อมูลที่ขัดกัน','Conflicting accounts'),d.disputed)+field('unknown',t('สิ่งที่ยังไม่ทราบ','Open question'),d.unknown),
    number('days',t('สมมติว่าทีมมีเวลากี่วัน (0 ถึง 40)','Available analyst days (0 to 40)'),d.days,40)+
    `<p>${t('กำหนดน้ำหนักแต่ละข้อได้ 0 ถึง 50 คะแนน ส่วนที่เหลือจาก 100 เป็นน้ำหนักความพร้อมด้านเวลา','Assign 0 to 50 points each. The balance of 100 weights capacity.')}</p><div class="fields">${number('fit',t('กลยุทธ์','Strategic fit'),d.fit,50)}${number('ready',t('ความพร้อมของแฟ้ม','File readiness'),d.ready,50)}</div><p id="balance"></p>`
  ][step]
  return title('Organization profile',visitor?t('ใช้ข้อมูลสมมติเท่านั้น เก็บในแท็บนี้จนกว่าจะปิดหรือล้างเดโม','Sample data only. Records stay in this tab until you close or reset it.'):t('ระบุโจทย์ของทีม แล้วปรับข้อมูลสมมติสำหรับการทดสอบ','Edit the fictional brief to match the scenario you want to test.'))+grid(
  `<div class="row"><h2>${['Research brief','Evidence notes','Working assumptions'][step]}</h2><span>${step+1} / 3</span></div>
  <form id="profile" class="stack">${body}<div class="actions end">${step?btn(t('ย้อนกลับ','Back'),'back'):''}${submit(step===2?t('ยืนยันและเปรียบเทียบ','Confirm and compare'):t('ถัดไป','Continue'),step===2&&(reader()||active()))}</div></form> ${step===0?'<div class="brief-art"><img src="/ui/illustration.svg" width="600" height="450" alt=""></div>':''}`,
  (step===0?instrument(p||defaults()):'')+note('Review context',t('ใช้ข้อมูลสมมติเท่านั้น หากข้อมูลไม่ครบให้ระบุว่า “ยังไม่ทราบ” เมื่อยืนยันฉบับใหม่ ให้ทบทวนมติและแผนอีกครั้ง','Use synthetic data only. Write “Unknown” for missing information. Confirming a revision requires a fresh decision and plan.'))+
  `<section><h2>${p?'Saved profile':'Draft summary'}</h2></section>${dl([[labels[0],d.need],[t('ผู้ใช้ผล','Beneficiary'),d.beneficiary],[t('ข้อเท็จจริง','Fact'),d.fact],[t('ข้อมูลขัดแย้ง','Conflict'),d.disputed],[t('ยังไม่ทราบ','Unknown'),d.unknown]])}
  ${p?`<p>v${esc(p.version)} / ${date(p.at)} / ${p.actor}</p>${btn(t('ดูผลที่บันทึก','View saved comparison'),'page1','link')}`:''}`)
}
function bars(n,max=100){
  return `<svg viewBox="0 0 100 3" preserveAspectRatio="none" aria-hidden="true"><rect width="100" height="3" fill="#dce6ea"/><rect width="${n*100/max}" height="3" fill="#707BC6"/></svg>`
}
function evidence(row){
  const h=profile().hypotheses.find(item=>item.id===row.id)
  return `<section><h2>Evidence workbench</h2><p>${esc(h.objective)}</p><p>${esc(h.action)}. ${esc(h.evidenceKey)} = ${h.evidenceValue}.</p>${dl([[t('ผู้ใช้ผล','Beneficiary'),h.beneficiary]])}${dl([[t('ข้อจำกัด','Constraint'),h.constraint],[t('ตรวจสอบต่อ','Next check'),h.nextStep]])}<hr><p>${row.locator}</p><blockquote>${esc(row.excerpt)}</blockquote>
  ${dl([['Source',row.owner+' / v'+row.version],['Issued',row.issued],['Fixture checked',row.verified],['Access',row.rights],['Review',row.state],['Documented',row.checks.join(', ')],['Gap',row.gap]])}</section>`
}
function evaluate(){
  const p=profile(), old=s.profiles.at(-2)
  const changed=old?s.sources.map(row=>{
    const before=old.ranking.find(x=>x.id===row.id).score, after=p.ranking.find(x=>x.id===row.id).score
    const days=Math.max(0,row.days-p.days)
    return '<tr><td>'+row.id+'</td><td>'+before.toFixed(2)+'</td><td>'+after.toFixed(2)+'</td><td>'+days+'</td></tr>'
  }).join(''):''
  return title('Opportunity comparison',t('แยกคะแนนตามเกณฑ์ออกจากความครบถ้วนของหลักฐาน','Scores reflect your priorities. Evidence coverage is shown separately.'))+
  grid(`${instrument(p)}<div class="row"><h2>Three hypotheses</h2>${btn(t('แก้สมมติฐาน','Edit assumptions'),'edit','link')}</div>
  <p>${p.days} ${t('วัน','days')} / Fit ${p.fit} / Readiness ${p.ready} / Capacity ${100-p.fit-p.ready}</p>
  ${old?`<div class="output"><h3>Previous ranking</h3><table><thead><tr><th>ID</th><th>v${old.version}</th><th>v${esc(p.version)}</th><th>${t('ขาด (วัน)','Days short')}</th></tr></thead><tbody>${changed}</tbody></table><p>${old.days} ${t('วัน','days')}, ${rankText(old.ranking)}</p><p>${t('วันที่เพิ่มขึ้นช่วยลดผลหักคะแนนเมื่อเวลาไม่พอ น้ำหนักที่ปรับจะเปลี่ยนสัดส่วนของแต่ละเกณฑ์','Extra days reduce shortfall penalties. Weight edits change each criterion’s contribution.')}</p></div>`:''}
  <div>${p.ranking.map(({id,score})=>{
    const row=s.sources.find(r=>r.id===id)
    return `<section class="rank ${selected===id?'active':''}"><div class="row"><h3>${id}. ${esc(p.hypotheses.find(h=>h.id===id).proposal)}</h3><strong class="num">${score.toFixed(2)}</strong></div>${bars(score)}
    <p>Fit ${row.fit}, Readiness ${row.readiness}, ${row.days} ${t('วัน','days')}</p>
    <div class="row"><span>${t('หลักฐาน','Coverage')} ${row.coverage}/4</span>${btn(t('เปิดหลักฐาน ','Inspect ')+id,'source'+id,'link')}</div><p class="sub">${esc(p.hypotheses.find(h=>h.id===id).nextStep)}</p></section>`
  }).join('')}</div>
  <details><summary>${t('วิธีคำนวณคะแนน','How scoring works')}</summary>${t('ถ้าขาดเวลาหนึ่งวัน คะแนนด้านเวลาจะลดลง 5 จาก 100 ต่ำสุดคือ 0 แล้วจึงหาค่าเฉลี่ยถ่วงน้ำหนักของทั้งสามเกณฑ์ คะแนนเท่ากันถือว่าเสมอ','Capacity starts at 100 and loses 5 per day short, down to zero. Take the weighted mean of the three criteria. Equal scores share rank.')}</details>
  ${btn(t('บันทึกมติ','Open decision room'),'page2','primary')}`,
  evidence(s.sources.find(r=>r.id===selected))+note('Open question',esc(p.unknown)))
}
function decisions(){
 const p=profile()
 return title('Decision room',t('บันทึกเหตุผลและช่องว่างที่ต้องติดตาม','Record the reason and the evidence still needed.'))+
 grid(`<h2>Review v${esc(p.version)}</h2><p>${esc(p.need)}</p><p>${rankText(p.ranking)}</p>
 <form id="decision" class="stack"><label>${t('โครงการ','Opportunity')}<select name="choice">${s.sources.map(r=>`<option value="${esc(r.id)}" ${selected===r.id?'selected':''}>${esc(r.id)}. ${esc(p.hypotheses.find(h=>h.id===r.id).proposal)}</option>`).join('')}</select></label>
 <label>${t('มติ','Decision')}<select name="disposition">${['Research more','Go','Hold','Stop'].map(v=>`<option>${v}</option>`).join('')}</select></label>
 ${field('reason',t('เหตุผลที่เลือกและสิ่งที่ต้องตรวจเพิ่ม','Reason and remaining checks'),'',600)}
 <p>${t('Go และ Research more เปิดให้วางแผนศึกษาได้เท่านั้น มติใหม่จะแทนที่แผนที่ยังไม่เสร็จ','Go and Research more allow planning only. A new decision supersedes unfinished plans.')}</p>${submit(t('บันทึกมติ','Save decision'),reader()||active())}</form>`,
 `<section><h2>Decision history</h2>${s.decisions.slice().reverse().map(d=>`<div class="history"><b>${esc(d.choice)} / ${esc(d.disposition)}</b><p>${esc(d.reason)}</p><time>${date(d.at)} / ${esc(d.actor)} / v${d.profile}</time></div>`).join('')||`<p>${t('ยังไม่มีมติ','No decision saved')}</p>`}</section>`+note('Conflict',esc(p.disputed))+note('Evidence gap',esc(s.sources.find(r=>r.id===selected).gap)))
}
function audit(p){
 return `<section><h2>Run history</h2>${p.runs.map((r,i)=>`<div class="history"><b>${i+1}. ${esc(r.state)}</b><p>${esc(r.id)}</p><p>${esc(r.message||'')} ${r.elapsedMs!=null?r.elapsedMs+' ms':''}</p></div>`).join('')||`<p>${t('ยังไม่ได้ส่งงาน','No submissions')}</p>`}</section>
 <section><h2>Activity</h2>${s.events.filter(e=>e.plan===p.version).reverse().map(e=>`<div class="history">${esc(e.action)}<p class="sub">${esc(e.actor)} / ${date(e.at)}</p></div>`).join('')}</section>`
}
function execute(){
 const p=plan(), d=decision(), st=p?.state
 if(!d||d.profile!==profile()?.version||['Hold','Stop'].includes(d.disposition))return empty('Research mission',t('ต้องมีมติ Go หรือ Research more สำหรับข้อมูลฉบับปัจจุบัน','Save Go or Research more for the current profile first.'),2)
 const make=`<form class="stack" id="plan"><label>${t('ขีดจำกัดเวลา','Time limit')}<select name="seconds"><option value="10">10 s</option><option value="20">20 s</option></select></label>${submit(t('สร้างแผนฉบับใหม่','Create plan version'),reader())}</form>`
 const fresh=!p||st==='Superseded'
 const prev=s.plans.at(-2)
 const act=(a,th,en)=>btn(t(th,en),a,'primary',reader())
 return title('Research mission',d.choice+' / '+d.disposition+' / '+esc(d.reason))+
 grid(`<div class="row"><h2>Sensitivity study</h2><b>${fresh?'Draft':'v'+p.version+' / '+st}</b></div>
 <p>${t('ตรวจว่าตัวเลือกใดนำเมื่อเปลี่ยนเวลาที่มีและน้ำหนักการตัดสินใจ','Which option leads as capacity and priorities change?')}</p>
 ${dl([['Input','Profile v'+d.profile+' / '+rankText(profile().ranking)],['Method','51 × 51 weight pairs, 41 day settings'],['Limits','106,641 scenarios / 2 attempts / 0 THB budget'],['Tool','sensitivity-v1 / Local CPU only'],['Output','Rank counts and daily scores']])}
 <p>${t('ตรวจข้อมูล คำนวณ แล้วตรวจผลรวม หยุดเมื่อเกินเวลา ข้อมูลไม่ตรง หรือขอยกเลิก ไม่มีการส่งข้อมูลออก','Validate inputs, calculate, verify totals. Stop on timeout, input mismatch or cancellation. No data transfer.')}</p>
 ${fresh?make:`<div class="ruled stack"><p>${esc(p.spec.seconds)} s / ${esc(p.hash.slice(0,16))}</p>
 ${prev?`<p>${t('ฉบับก่อน','Previous')} v${prev.version}, ${prev.spec.seconds} s, decision ${prev.spec.snapshot.decision.version}. ${t('ฉบับนี้','Current')} v${esc(p.version)}, ${esc(p.spec.seconds)} s, decision ${d.version}.</p>`:''}
 <details><summary>${t('ตรวจแผนและข้อมูลนำเข้า','Inspect frozen plan')}</summary><pre>${esc(JSON.stringify(p.spec,null,2))}</pre></details>
 ${st==='Pending approval'?act('approve','อนุมัติแผนฉบับนี้','Approve this version'):''}
 ${st==='Approved'?act('submit','เริ่มคำนวณ','Run study'):''}
 ${active()?`<p role="status">${st}</p>`+(st!=='Cancel requested'?act('cancel','ขอยกเลิก','Request cancellation'):''):''}
 ${['Failed','Cancelled'].includes(st)?`<p class="warning">${esc(p.runs.at(-1).message)}</p>`+(p.runs.length<2?act('retry','ลองใหม่','Retry study'):t('ครบจำนวนครั้งแล้ว สร้างแผนใหม่','Attempts used. Create a new plan.')):''}
 ${p.result?btn(t('เปิดรายงาน','Open dossier'),'page4','primary'):''}
 ${p.reason?`<p>${esc(p.reason)}</p>`:''}
 ${['Approved','Pending approval','Review ready'].includes(st)?`<details><summary>${t('ขอแก้ไข','Request changes')}</summary><form id="revise" class="stack">${field('reason',t('เหตุผล','Reason'),'',600)}${submit(t('ส่งกลับ','Return for revision'),reader())}</form></details>`:''}
 ${!active()?`<details><summary>${t('แก้แผนและขออนุมัติใหม่','Revise and renew approval')}</summary>${make}</details>`:''}</div>`}`,
 fresh?note('Scope',t('การอนุมัติครอบคลุมเฉพาะแผนที่ตรวจแล้วและการลองใหม่หนึ่งครั้ง','Approval covers this exact plan and one retry.')):audit(p))
}
function learn(){
 const available=s.plans.filter(p=>p.result)
 const p=available.find(x=>x.version===past)||available.at(-1)
 if(!p)return empty('Decision dossier',t('ยังไม่มีผลที่ตรวจสอบได้','No result available for review.'),3)
 const r=p.result, snap=p.spec.snapshot, d=snap.decision
 const learn=s.learning.find(x=>x.plan===p.version)
 return title('Decision dossier',`v${esc(p.version)} / ${esc(p.state)} / ${esc(d.choice)} / ${esc(d.disposition)}`)+
 grid(`<div class="row"><h2>Rank sensitivity</h2>${btn(t('บันทึก JSON','Export JSON'),'export','link')}</div>
 <p>${esc(d.reason)}</p><p class="output">${esc(snap.profile.goal)} / ${esc(snap.profile.days)} ${t('วัน','days')}, ${rankText(r.baseline)}</p>
 <p>${t('จำนวนครั้งที่แต่ละทางเลือกนำจาก 106,641 สถานการณ์ ผลเสมอนับแยกต่างหาก','Sole leads across 106,641 scenarios. Ties are counted separately.')}</p>
 <div>${r.totals.map((n,i)=>`<div class="rank"><div class="row"><b>${snap.profile.hypotheses[i]?.proposal||t('เสมอ','Tie')}</b><strong>${n.toLocaleString('en-US')}</strong></div>${bars(n,r.scenarios)}</div>`).join('')}</div>
 ${instrument(snap.profile,r.sweep)}
 ${note('Limits',t('ความถี่ขึ้นกับช่วงของค่าที่กำหนด ใช้ประกอบการทบทวนเท่านั้น ยังสรุปโอกาสสำเร็จทางคลินิกหรือเชิงตลาดไม่ได้','Counts depend on the chosen grid. They cannot establish clinical or commercial success.'))}
 ${learn?note('Reviewed learning',esc(learn.note)+' / '+learn.actor+' / '+date(learn.at)):p.state==='Review ready'?`<form class="stack" id="accept">${field('reason',t('สิ่งที่ทีมเรียนรู้และต้องติดตาม','Learning and next check'),'',600)}${submit(t('รับรองบันทึกการทบทวน','Accept review note'),reader())}</form>`:''}
 <details><summary>${t('หลักฐานและข้อมูลนำเข้า','Evidence and inputs')}</summary><pre>${esc(JSON.stringify(snap,null,2))}</pre></details>`,
 `<label>${t('ฉบับรายงาน','Dossier version')}<select id="past">${available.map(x=>`<option value="${esc(x.version)}" ${x.version===p.version?'selected':''}>v${esc(x.version)} / ${esc(x.state)}</option>`).join('')}</select></label>
 ${dl([['Tool',p.spec.tool],['Approval',p.approval.actor+' / '+date(p.approval.at)],['Result SHA-256',p.resultHash],['Open question',snap.profile.unknown]])}${audit(p)}`)
}
function empty(h,txt,index){
 return title(h,txt)+btn(views[index],'page'+index,'primary')
}
function balance(){
 if($('#balance'))$('#balance').textContent=t('น้ำหนักด้านเวลา ','Capacity weight ')+(100-Number($('[name=fit]').value)-Number($('[name=ready]').value))

}
function render(focus=true){
 document.documentElement.lang=lang
 $('#lang').textContent=lang==='th'?'English':'ไทย'
 if(!user?.scope)return signIn()
 $('#account').innerHTML=visitor?`<span>${t('เดโมในแท็บนี้','Tab-only demo')}</span>${btn(t('ล้างเดโม','Reset demo'),'logout')}`:`<span>${user.scope} / ${user.role}</span>${btn(t('ออก','Sign out'),'logout')}`
 nav.innerHTML=views.map((v,i)=>`<button data-action="page${i}" ${page===i?'aria-current="step"':''}><svg viewBox="0 0 24 24" aria-hidden="true"><path d="${paths[i]}" fill="none" stroke="currentColor" stroke-width="1.75"/></svg>${v}</button>`).join('')+`<p>${t('ข้อมูลสมมติ','Synthetic data')}<br>${t('ประมวลผลในเครื่อง','Local processing')}</p>`
 main.innerHTML=!profile()&&page?empty(views[page],t('ยืนยันข้อมูลองค์กรก่อน','Confirm the organization profile first.'),0):[discover,evaluate,decisions,execute,learn][page]()
 balance()
 if(focus&&main.animate&&!matchMedia('(prefers-reduced-motion: reduce)').matches){
   const heading=main.querySelector('h1')
   const side=main.querySelector('aside')
   heading?.animate([{transform:'translateY(12px)',clipPath:'inset(0 0 90% 0)'},{transform:'translateY(0)',clipPath:'inset(0 0 -12% 0)'}],{duration:560,easing:'cubic-bezier(.2,.7,.2,1)'})
   side?.animate([{opacity:.3,transform:'translateY(10px)'},{opacity:1,transform:'translateY(0)'}],{duration:620,easing:'ease-out'})
 }
 if(focus){main.focus({preventScroll:true});window.scrollTo(0,0)}
 clearTimeout(timer)
 if(active())timer=setTimeout(poll,350)
}
async function poll(){
 if(busy){timer=setTimeout(poll,400);return}
 try{
  const old=s.revision, fresh=await api(user.scope+'/state')
  if(!busy&&fresh.revision>old){
    s=fresh
    if(page===3){render(false);$('#notice').textContent=plan().state;return}
  }
 }catch(e){message(e.message)}
 if(active())timer=setTimeout(poll,500)
}
async function start(){
 user=await api('session')
 if(user.scope){
  s=await api(user.scope+'/state')
  selected=decision()?.choice||profile()?.ranking[0].id||'A'
  page=Number(sessionStorage['view'+user.scope])||0
 }
 render()
}
async function write(path,data,to){
 await api(user.scope+'/'+path,{...data,revision:s.revision})
 s=await api(user.scope+'/state')
 if(path==='profile'){draft={};step=0;selected=profile().ranking[0].id}
 if(path==='plan')past=null
 go(to)
}
function go(i){page=i;sessionStorage['view'+user.scope]=i;render()}
function command(action,reason=''){
 return write('command',{action,version:plan().version,hash:plan().hash,reason},action==='accept'?4:3)
}
async function safe(fn){
 if(busy)return
 busy=true;message()
 try{await fn()}catch(e){message(e.message)}finally{busy=false}
}
function fields(form){
 const data=Object.fromEntries(new FormData(form))
 for(const k of ['days','fit','ready','seconds'])if(k in data)data[k]=Number(data[k])
 return data
}
document.addEventListener('submit',e=>{
 e.preventDefault()
 const id=e.target.id, data=fields(e.target)
 safe(async()=>{
 if(id==='login'){await api('login',data);await start()}
 else if(id==='profile'){
   Object.assign(draft,data)
   if(step<2){step++;render()}
   else await write('profile',{...defaults(),...Object.fromEntries(Object.keys(defaults()).map(k=>[k,draft[k]??profile()?.[k]??defaults()[k]])),confirm:true},1)
 }else if(id==='decision')await write(id,data,['Hold','Stop'].includes(data.disposition)?2:3)
 else if(id==='plan')await write(id,data,3)
 else await command(id,data.reason)
 })
})
document.addEventListener('input',e=>{
 if(e.target.id==='dayslide')slide()
 if(e.target.closest('#profile'))Object.assign(draft,fields($('#profile')))
 balance()
})
document.addEventListener('change',e=>{
 if(e.target.id==='past'){past=Number(e.target.value);render()}
 if(e.target.name==='goal'){
   const goal=e.target.value
   const [fit,ready]={portfolio:[40,30],access:[15,50],capacity:[10,10]}[goal]
   Object.assign(draft,{goal,fit,ready})
 }
 if(e.target.name==='choice'){
  selected=e.target.value
  $('aside section:last-child p').textContent=s.sources.find(r=>r.id===selected).gap
 }
})
document.addEventListener('click',e=>{
 const el=e.target.closest('button')
 if(!el||el===theme||el.type==='submit'&&el.form)return
 const a=el.dataset.action
 safe(async()=>{
 if(el.id==='lang'){
   const saved=main.querySelector('form:not(#login)'), values=saved?fields(saved):{}
   localStorage.deskLanguage=lang=lang==='th'?'en':'th';render(false)
   if(saved)for(const k in values){const node=main.querySelector('[name="'+k+'"]');if(node)node.value=values[k]}
   balance()
  }else if(a==='logout'){
    if(visitor&&!confirm(t('ล้างข้อมูลเดโมทั้งหมดในแท็บนี้หรือไม่','Clear all demo records in this tab?')))return
    await api('logout',{});sessionStorage.removeItem('view'+user.scope);location.reload()
  }
 else if(a.startsWith('page'))go(Number(a.at(-1)))
 else if(a==='edit'){step=2;go(0)}
 else if(a==='back'){step--;render()}
 else if(a.startsWith('source')){
  selected=a.at(-1);render(false)
  const target=$('aside');target.tabIndex=-1;target.focus({preventScroll:true})
  if(innerWidth<=840)target.scrollIntoView()
 }else if(a==='export'){
   const p=s.plans.find(x=>x.version===Number($('#past').value))
   const file={scope:user.scope,plan:p,history:s.decisions.filter(x=>x.version<=p.spec.snapshot.decision.version),
     events:s.events.filter(e=>e.plan===p.version),learning:s.learning.filter(x=>x.plan===p.version),
     limitations:'Synthetic grid counts only. No probability, legal or clinical inference.'}
   const link=document.createElement('a')
   link.href=URL.createObjectURL(new Blob([JSON.stringify(file,null,2)],{type:'application/json'}))
   link.download='dossier-v'+p.version+'.json';link.click();setTimeout(()=>URL.revokeObjectURL(link.href),5000)
 }else await command(a)
 })
})
safe(start)
