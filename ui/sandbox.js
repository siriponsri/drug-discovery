import {compare, validResult} from './calculate.js'
const KEY='portfolio-visitor-sandbox-v1', ACTIVE=['Queued','Running','Cancel requested'], MAX=20
const now=()=>new Date().toISOString(), clone=x=>structuredClone(x)
const initial=()=>({revision:0,profiles:[],decisions:[],plans:[],events:[],learning:[]})
let expectedRows
let state, worker=null, deadline=null, chain=Promise.resolve()
const fixtures=fetch('/ui/fixtures.json').then(r=>{if(!r.ok)throw Error('Synthetic fixtures unavailable');return r.json()}).then(x=>{
  if(!Array.isArray(x.sources)||x.sources.length!==3||!x.objectives)throw Error('Invalid synthetic fixtures')
  expectedRows=x.reference
  return x
})
const safe=x=>typeof x==='string'?!/[<>]/.test(x):Array.isArray(x)?x.every(safe):x&&typeof x==='object'?Object.entries(x).every(([k,v])=>safe(k)&&safe(v)):true
function load(){
  try {const raw=sessionStorage.getItem(KEY); if(!raw)return initial(); if(raw.length>1500000)throw Error(); const x=JSON.parse(raw)
    if(!safe(x)||!Number.isSafeInteger(x.revision)||!['profiles','decisions','plans','events','learning'].every(k=>Array.isArray(x[k])&&x[k].length<=200))throw Error()
    return x
  } catch {sessionStorage.removeItem(KEY);return initial()}
}
function save(){const raw=JSON.stringify(state);if(raw.length>1500000)throw Error('Sandbox storage limit reached');sessionStorage.setItem(KEY,raw)}
function event(actor,action,meta={}){state.events.push({at:now(),actor,action,...meta});if(state.events.length>200)state.events.shift()}
function commit(){state.revision++;save();return {revision:state.revision}}
function check(ok,msg='Action not available'){if(!ok)throw Error(msg)}
function canonical(x){if(Array.isArray(x))return x.map(canonical);if(x&&typeof x==='object')return Object.fromEntries(Object.keys(x).sort().map(k=>[k,canonical(x[k])]));return x}
async function digest(x){const bytes=new TextEncoder().encode(JSON.stringify(canonical(x)));return Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),b=>b.toString(16).padStart(2,'0')).join('')}
function finish(p,status,message){const run=p.runs.at(-1);if(!run)return;Object.assign(run,{state:status,ended:now(),message});if(run.startedMs!=null){run.elapsedMs=Math.max(0,Date.now()-run.startedMs);delete run.startedMs}p.state=status;event('Worker',status,{plan:p.version,run:run.id,reason:message})}
function idle(){const p=state.plans.at(-1);if(!p)return;check(!ACTIVE.includes(p.state),'Wait for the worker to stop');if(['Pending approval','Approved','Failed','Cancelled','Review ready'].includes(p.state)){p.state='Superseded';event('System','Superseded',{plan:p.version})}}
function text(v,min,max){check(typeof v==='string'&&v.trim().length>=min&&v.trim().length<=max&&!/[<>]/.test(v),'Check the required fields and ranges');return v.trim()}
function exact(body,allowed){check(body&&typeof body==='object'&&!Array.isArray(body)&&Object.keys(body).every(k=>allowed.includes(k)),'Invalid request')}
function integer(v,min,max){check(Number.isInteger(v)&&v>=min&&v<=max,'Check the required fields and ranges');return v}
function stopWorker(){if(worker)worker.terminate();worker=null;if(deadline)clearTimeout(deadline);deadline=null}
function launch(version,id,snapshot,seconds){
  setTimeout(()=>{
    const p=state.plans.at(-1), run=p?.runs.at(-1)
    if(!p||p.version!==version||run?.id!==id||p.state!=='Queued')return
    try {
      worker=new Worker(new URL('./calculate.js',import.meta.url),{type:'module'})
      p.state='Running';Object.assign(run,{state:'Running',started:now(),startedMs:Date.now()});event('Worker','Running',{plan:version,run:id});commit()
      const current=worker
      deadline=setTimeout(()=>{if(worker!==current)return;stopWorker();finish(p,'Failed','Deadline exceeded');commit()},seconds*1000)
      current.onerror=()=>{if(worker!==current)return;stopWorker();finish(p,'Failed','Worker error');commit()}
      current.onmessage=async e=>{
        if(worker!==current)return
        const result=e.data?.result
        if(!validResult(result,snapshot,expectedRows)){stopWorker();finish(p,'Failed','Invalid artifact');commit();return}
        const hash=await digest(result);if(worker!==current)return
        if(Date.now()-run.startedMs>=seconds*1000){stopWorker();finish(p,'Failed','Deadline exceeded');commit();return}
        stopWorker();p.result=result;p.resultHash=hash;finish(p,'Review ready','Output checks passed');commit()
      }
      current.postMessage(snapshot)
    } catch {stopWorker();finish(p,'Failed','Worker error');commit()}
  },0)
}
async function handle(path,body){
  if(path==='session')return {scope:'personal',role:'Lead',actor:'Visitor'}
  if(path==='logout'){stopWorker();sessionStorage.removeItem(KEY);state=initial();return {ok:true}}
  check(typeof path==='string'&&path.startsWith('personal/'),'Project denied')
  const action=path.slice(9), f=await fixtures
  if(action==='state')return {...clone(state),sources:clone(state.profiles.at(-1)?.evidence||f.sources),tool:'sensitivity-v1'}
  check(body&&(body.revision===state.revision||(body.action==='cancel'&&state.plans.at(-1)?.state==='Running'&&body.revision===state.revision-1)),'Record changed. Reload and check the latest version.')
  check(['profile','decision','plan','command'].includes(action),'Action not available')
  if(action==='profile'){
    exact(body,['revision','goal','need','beneficiary','fact','disputed','unknown','days','fit','ready','confirm'])
    check(body.confirm===true&&['portfolio','access','capacity'].includes(body.goal),'Confirmation required')
    const p={goal:body.goal,need:text(body.need,3,300),beneficiary:text(body.beneficiary,2,120),fact:text(body.fact,2,300),disputed:text(body.disputed,2,300),unknown:text(body.unknown,2,300),days:integer(body.days,0,40),fit:integer(body.fit,0,50),ready:integer(body.ready,0,50),version:state.profiles.length+1,actor:'Visitor',at:now()}
    check(state.profiles.length<MAX,'Sandbox history limit reached');idle()
    const rows=clone(f.sources);p.ranking=compare(rows,p);p.evidence=rows
    p.hypotheses=rows.map((row,i)=>{const [proposal,action,criterion]=f.objectives[p.goal][i],gap=Math.max(0,row.days-p.days);return {id:row.id,objective:p.need,beneficiary:p.beneficiary,proposal,action,evidenceKey:criterion,evidenceValue:row[criterion],hypothesis:action+' for '+p.beneficiary+'. Check '+criterion+' ('+row[criterion]+') in '+row.locator+'.',constraint:row.id==='A'?p.disputed:row.id==='B'?p.unknown:p.fact,nextStep:(gap?'Find '+gap+' additional analyst days. ':'')+row.gap}})
    state.profiles.push(p);event('Visitor','Profile confirmed',{profile:p.version});return commit()
  }
  if(action==='decision'){
    exact(body,['revision','choice','disposition','reason']);const p=state.profiles.at(-1);check(p&&['A','B','C'].includes(body.choice)&&['Go','Research more','Hold','Stop'].includes(body.disposition));const reason=text(body.reason,3,600);check(state.decisions.length<MAX,'Sandbox history limit reached');check(JSON.stringify(p.evidence)===JSON.stringify(f.sources),'Confirm the updated evidence first');idle()
    const d={choice:body.choice,disposition:body.disposition,reason,version:state.decisions.length+1,profile:p.version,actor:'Visitor',at:now(),sources:clone(f.sources)};state.decisions.push(d);event('Visitor',d.disposition,{decision:d.version,choice:d.choice});return commit()
  }
  if(action==='plan'){
    exact(body,['revision','seconds']);check([10,20].includes(body.seconds),'Unsupported time limit');const d=state.decisions.at(-1),p=state.profiles.at(-1);check(d&&p&&d.profile===p.version&&['Go','Research more'].includes(d.disposition));check(JSON.stringify(d.sources)===JSON.stringify(f.sources),'Revisit the evidence');check(state.plans.length<MAX,'Sandbox history limit reached');idle()
    const version=state.plans.length+1,spec={version,scope:'personal',snapshot:{profile:clone(p),decision:clone(d),sources:clone(d.sources)},tool:'sensitivity-v1',objective:'Check rank sensitivity to capacity and priorities',steps:[{type:'validate',depends:[]},{type:'enumerate',depends:['validate']},{type:'verify',depends:['enumerate']}],limit:106641,seconds:body.seconds,spend:0,attempts:2,permissions:['Local calculation','Save project result'],artifact:'Rank counts and fixed-weight day sweep',stop:'Cancel, time limit, changed input or invalid output',acceptance:'41 rows of 2601 cases and a matching baseline'}
    state.plans.push({version,spec,hash:await digest(spec),state:'Pending approval',actor:'Visitor',created:now(),runs:[]});event('Visitor','Plan saved',{plan:version});return commit()
  }
  exact(body,['revision','version','hash','action','reason']);const p=state.plans.at(-1);check(p&&body.version===p.version&&body.hash===p.hash&&p.hash===await digest(p.spec),'Plan changed');const st=p.state, a=body.action, reason=body.reason===undefined?'':text(body.reason,0,600)
  if(a==='approve'){check(st==='Pending approval');p.approval={hash:p.hash,actor:'Visitor',at:now()};p.state='Approved'}
  else if(a==='revise'){check(['Pending approval','Approved','Review ready'].includes(st)&&reason.length>=3);p.state='Revision required';p.reason=reason}
  else if(a==='submit'||a==='retry'){check(a==='submit'?st==='Approved':['Failed','Cancelled'].includes(st));check(p.approval?.hash===p.hash&&p.runs.length<p.spec.attempts);const id=crypto.randomUUID().replaceAll('-','');p.runs.push({id,queued:now(),actor:'Visitor',state:'Queued'});p.state='Queued';event('Visitor',p.state,{plan:p.version});const response=commit();launch(p.version,id,clone(p.spec.snapshot),p.spec.seconds);return response}
  else if(a==='cancel'){check(['Queued','Running'].includes(st));stopWorker();p.state='Cancel requested';event('Visitor',p.state,{plan:p.version});finish(p,'Cancelled','Worker stopped')}
  else if(a==='accept'){check(st==='Review ready'&&reason.length>=3&&await digest(p.result)===p.resultHash);p.state='Accepted';state.learning.push({plan:p.version,actor:'Visitor',at:now(),note:reason,resultHash:p.resultHash})}
  else throw Error('Action not available')
  event('Visitor',p.state,{plan:p.version});return commit()
}
state=load()
if(state.plans.length&&ACTIVE.includes(state.plans.at(-1).state)){const p=state.plans.at(-1);finish(p,p.state==='Cancel requested'?'Cancelled':'Failed','Process interrupted');commit()}
export function sandbox(path,body){const task=chain.then(()=>handle(path,body));chain=task.catch(()=>{});return task}
