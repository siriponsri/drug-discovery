import {compare, validResult} from './calculate.js'
const $=selector=>document.querySelector(selector)
const chapters=['Discover','Evaluate','Decide','Execute','Learn']
const paths=['M4 4h16v16H4zM8 9h8M8 14h5','M3 19h18M5 15V9m7 6V4m7 11v-4','M3 12l6 6L21 5','M6 4l13 8L6 20z','M4 3h12l4 4v14H4zM8 11h8M8 16h8']
let lang=localStorage.deskLanguage||'th', theme=localStorage.deskTheme||'light'
const t=(th,en)=>lang==='th'?th:en
const visitor=document.documentElement.dataset.mode==='visitor'
let i=0, days=12, pick='B', choice='Research more', approved=false, result=null, version=1, seconds=10, worker, pending, error='', sources, reference
const profile=()=>({days,fit:40,ready:30})
const order=()=>compare(sources,profile())
const allowed=()=>['Go','Research more'].includes(choice)
const options=(arr,chosen,attr)=>'<div class="choice">'+arr.map(k=>`<button data-${attr}="${k}" aria-pressed="${k===chosen}">${k}</button>`).join('')+'</div>'
const sample=(name,content)=>`<div class="example stack"><h3>${name}</h3>${content}</div>`
const action=(name,label,disabled=false)=>`<button id="${name}" ${disabled?'disabled':''}>${label}</button>`
const bar=(name,num,max,txt)=>`<div class="plotline"><b>${name}</b><svg viewBox="0 0 100 2" preserveAspectRatio="none" aria-hidden="true"><rect width="100" height="2" fill="#dcddca"/><rect width="${num*100/max}" height="2" fill="#707bc6"/></svg><b>${txt}</b></div>`
function rank(){
 $('#day').textContent=days+t(' วัน',' days')
 $('#ranking').innerHTML=order().map(x=>bar(x.id,x.score,100,x.score.toFixed(2))).join('')
 $('#leading').textContent=t('อันดับแรก ','Leader ')+order()[0].id
}
function content(){
 const row=sources.find(x=>x.id===pick)
 switch(i){
 case 0:return [
 'Set the brief',
 t('ทีมมีเวลาทบทวนหลักฐานจำกัด ควรเริ่มจากโครงการใด ลองเลื่อนจาก 12 เป็น 32 วัน แล้วสังเกตว่าอันดับแรกเปลี่ยนเมื่อไร','Three projects compete for analyst time. Move from 12 to 32 days and watch when the leader changes.'),
 t('ในหน้าทำงาน เลือกจัดลำดับโครงการ ระบุสิ่งที่ยังไม่รู้ แล้วกดยืนยัน เกณฑ์ตัวอย่างคือกลยุทธ์ 40 ความพร้อมของแฟ้ม 30 และเวลา 30','In the workspace, choose Prioritize projects, record unknowns and confirm. This exercise uses 40 points for fit, 30 for file readiness and 30 for capacity.'),
 sample('Analyst capacity',`<img src="/ui/illustration.svg" alt=""><label><span class="row"><span>${t('เวลาที่มี','Available time')}</span><output id="day"></output></span><input type="range" min="0" max="40" id="days" value="${days}"></label><div id="ranking"></div><p id="leading" class="output" role="status"></p>`)]
 case 1:return [
 'Trace the evidence',
 t('เลือกโครงการ A, B หรือ C เพื่อดูข้อความต้นทาง จำนวนหลักฐานที่มีและประเด็นที่ยังต้องตรวจ','Choose A, B or C to inspect its source, coverage and unresolved question.'),
 t('เวลา 12 วันทำให้ B นำ ส่วน A นำตั้งแต่ 29 วันขึ้นไป คะแนนถ่วงน้ำหนักไม่ได้บอกว่าหลักฐานครบหรือว่ายาจะได้ผล','B leads at 12 days. A leads from day 29. The score does not measure evidence coverage or clinical success.'),
 sample('Evidence workbench',options(['A','B','C'],pick,'pick')+`<p><b>${row.title}</b></p><p>${row.excerpt}</p><p class="detail">${row.locator}, v${row.version}<br>${row.owner}, ${row.coverage}/4</p><p class="output">${row.gap}</p>`)]
 case 2:return [
 'Choose a decision',
 t('ลองเลือก Hold แล้วเปลี่ยนเป็น Research more เพื่อดูว่าขั้นตอนถัดไปเปลี่ยนอย่างไร','Try Hold, then Research more. See which action becomes available.'),
 t('ในหน้าทำงาน ให้เลือกโครงการและบันทึกเหตุผล การเลือก Go ยังต้องรออนุมัติแผนก่อนคำนวณ','In the workspace choose a project and save a rationale. Even a Go decision requires approval of a separate plan.'),
 sample('Decision room',`<p>${pick}. ${row.title}</p>`+options(['Go','Research more','Hold','Stop'],choice,'choice')+`<p class="output">${allowed()?t('สร้างแผนได้ ตรวจขอบเขตก่อนอนุมัติ','Planning is available. Review scope before approval.'):t('ระงับการสร้างแผน กลับมาทบทวนมติได้','Planning is blocked. Revisit the decision when ready.')}</p>`)]
 case 3:return [
 'Approve a version',
 t('ลองอนุมัติ แล้วเปลี่ยนเวลาสูงสุด ระบบจะขออนุมัติฉบับใหม่ก่อนเริ่มคำนวณ','Approve a practice plan, then change the timeout. A new version requires fresh approval.'),
 t('เมื่อพร้อม ให้เริ่มคำนวณในแท็บนี้ หากงานในหน้าทำงานล้มเหลวหรือถูกยกเลิก ให้ตรวจประวัติแล้วลองใหม่ได้อีกหนึ่งครั้ง','Run the calculation here when ready. In the workspace, inspect a failed or cancelled attempt before retrying once.'),
 sample('Practice plan',!allowed()?`<p>${choice}</p>${action('return',t('กลับไปเลือกมติ','Review decision'))}`:`<p>v${version}, ${pick}, ${choice}, ${days} ${t('วัน','days')}</p><p>51 × 51 × 41 = 106,641 ${t('สถานการณ์','scenarios')}</p><p>sensitivity-v1 / ${seconds} s / 0 THB</p><p class="output" role="status">${error||(worker?'Running':result?'Review ready':approved?'Approved':'Pending approval')}</p><div class="actions">${action('approve',t('อนุมัติฉบับนี้','Approve version'),approved||worker)}${action('edit',t('เปลี่ยนเวลา','Change timeout'),worker)}${action('run',t('เริ่มคำนวณ','Run study'),!approved||worker||result)}</div>`)]
 default:return [
 'Review the result',
 t('นับจำนวนสถานการณ์ที่แต่ละโครงการนำเพียงรายเดียว แยกกรณีเสมอออกมา ตัวเลขนี้ขึ้นกับช่วงค่าที่กำหนด','Count scenarios with one leader and keep ties separate. These counts depend on the grid you chose.'),
 t('ในหน้าทำงาน เปิดรายงาน ตรวจข้อมูลนำเข้ากับประวัติการอนุมัติ บันทึกผลทบทวน แล้วส่งออก JSON ก่อนปิดแท็บ','In the workspace, open the dossier, check the inputs and approval history, save a review note and export JSON before closing the tab.'),
 sample('Decision dossier',result?`<p>${t('ผลการคำนวณแบบฝึกหัด','Practice run')} v${version}</p><div>${result.totals.map((n,j)=>bar(['A','B','C','='][j],n,result.scenarios,n.toLocaleString('en-US'))).join('')}</div><p class="detail">${t('เครื่องหมายเท่ากับแสดงกรณีเสมอ','The equals sign marks tied leaders.')}</p>`:`<p>${t('ยังไม่มีผลคำนวณ ให้ทำขั้นตอน Execute ก่อน','Run the approved exercise first to see results.')}</p>${action('return',t('กลับไปที่แผน','Go to plan'))}`)]
 }
}
function draw(move=false){
 document.documentElement.lang=lang
 document.documentElement.dataset.theme=theme
 $('#theme').textContent=theme==='dark'?'Light':'Dark'
 $('#lang').textContent=lang==='th'?'English':'ไทย'
 $('#open').textContent=visitor?t('เปิดเดโม','Open demo'):t('เปิดพื้นที่ทำงาน','Workspace')
 $('#intro').textContent=t('ทดลองได้โดยไม่แก้ข้อมูลในหน้าทำงาน ใช้เฉพาะข้อมูลสมมติ','Practice with synthetic data. Nothing here changes the workspace.')
 $('#rail').innerHTML=chapters.map((v,k)=>`<button data-i="${k}" ${i===k?'aria-current="step"':''}><svg viewBox="0 0 24 24" aria-hidden="true"><path d="${paths[k]}" fill="none" stroke="currentColor" stroke-width="1.7"/></svg>${v}</button>`).join('')
 const [head,body,hint,example]=content()
 $('#lesson').innerHTML=`<article class="stack"><h2>${head}</h2><p>${body}</p><p class="detail">${hint}</p></article>${example}`
 if(!i)rank()
 $('#prev').disabled=i===0
 $('#prev').textContent=t('ย้อนกลับ','Back')
 $('#next').textContent=i===4?$('#open').textContent:t('ถัดไป','Next')
 $('#counter').textContent=(i+1)+' / 5'
 $('#restart').textContent=t('เริ่มใหม่','Restart')
 $('#help').textContent=t('ปุ่มลัดและข้อมูลการใช้งาน','Keyboard and storage')
 $('#tips').textContent=t('ใช้ลูกศรซ้ายขวาเพื่อเปลี่ยนบท เมื่ออยู่บนแถบเลื่อนให้ปรับจำนวนวันแทน กด Escape เพื่อออกจากคู่มือ','Use the arrow keys to change chapters or adjust a focused slider. Escape opens the workspace.')+' '+(visitor?t('เดโมแยกตามแท็บ โหลดหน้าเดิมซ้ำได้ การล้างเดโมจะลบข้อมูลในแท็บนี้','The demo uses tab storage and survives reload. Reset clears this tab.'):t('พื้นที่ทำงานในเครื่องใช้ฐานข้อมูลแยกจากคู่มือ','The local workspace has its own database.'))
 if(move){$('#lesson').focus({preventScroll:true});if(innerWidth<780)$('#rail').scrollIntoView({block:'start'})}
}
function invalidate(){
 if(approved||worker||result)version++
 worker?.terminate();worker=null;clearTimeout(pending)
 result=null;approved=false;error=''
}
function run(){
 if(!approved||worker||result||!allowed())return
 const w=new Worker('/ui/calculate.js',{type:'module'})
 worker=w
 function done(data){
   if(w!==worker)return
   w.terminate();clearTimeout(pending);worker=null
   if(validResult(data,{sources,profile:profile()},reference))result=data
   else{approved=false;error=t('งานล้มเหลว กรุณาอนุมัติใหม่','Run failed. Approve again.')}
   draw()
 }
 w.onmessage=e=>done(e.data.result)
 w.onerror=()=>done()
 pending=setTimeout(()=>done(),seconds*1000)
 w.postMessage({sources,profile:profile()})
}
function page(n){
 if(n===5){location.assign('/');return}
 i=Math.max(0,Math.min(4,n));history.replaceState(null,'','#'+chapters[i].toLowerCase());draw(true)
}
document.addEventListener('input',e=>{
 if(e.target.id==='days'){days=Number(e.target.value);invalidate();rank()}
})
document.addEventListener('click',e=>{
 const b=e.target.closest('button')
 if(!b||!sources)return
 const {id,dataset:d}=b
 if(id==='prev'||id==='return')return page(i-1)
 if(id==='next')return page(i+1)
 if(d.i!=null)return page(Number(d.i))
 if(id==='restart'){invalidate();days=12;pick='B';choice='Research more';version=1;seconds=10;return page(0)}
 if(id==='theme')theme=localStorage.deskTheme=theme==='dark'?'light':'dark'
 if(id==='lang')lang=localStorage.deskLanguage=lang==='th'?'en':'th'
 if(d.pick&&pick!==d.pick){pick=d.pick;invalidate()}
 if(d.choice&&choice!==d.choice){choice=d.choice;invalidate()}
 if(id==='approve'&&allowed()){approved=true;error=''}
 if(id==='edit'){const v=version;invalidate();version=v+1;seconds=seconds===10?20:10}
 if(id==='run')run()
 draw()
 const target=id?document.getElementById(id):document.querySelector(d.pick?'[data-pick="'+pick+'"]':'[data-choice="'+choice+'"]')
 if(target&&!target.disabled)target.focus({preventScroll:true})
 else $('#lesson').focus({preventScroll:true})
})
document.addEventListener('keydown',e=>{
 if(!sources||e.ctrlKey||e.metaKey||e.altKey)return
 if(e.key==='Escape')return location.assign('/')
 if(e.target.matches('input'))return
 if(['ArrowLeft','ArrowRight'].includes(e.key)){e.preventDefault();page(Math.min(4,i+(e.key==='ArrowLeft'?-1:1)))}
})
try{
 const response=await fetch('/ui/fixtures.json')
 const fixture=await response.json()
 sources=fixture.sources
 reference=fixture.reference
 i=Math.max(0,chapters.findIndex(k=>k.toLowerCase()===location.hash.slice(1)))
 draw()
}catch{$('#lesson').textContent='Could not load the exercise. Reload to try again.'}
