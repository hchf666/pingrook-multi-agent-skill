'use strict';
(() => {
 const node=id=>document.getElementById(id);
 const esc=value=>String(value??'').replace(/[&<>"']/g,ch=>({
   '&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'
 }[ch]));
 let model,labels,work,signals,stages=[],stage='',query='',status='',knownOnly=false;
 let opened=new Set(),signature='',pending=null,request=null,language='zh';
 const L=(zh,en)=>language==='zh'?zh:en;
 const passed=s=>s.state==='done';
 const caret=()=>'<span class="caret" aria-hidden="true">›</span>';
 const icon=kind=>({book:'◇',out:'↗',talk:'',search:'⌕'})[kind]||'';
 const badge=s=>`<span class="step-badge" data-state="${s.state}">${labels[s.state]}</span>`;
 const field=(name,value)=>value?`<dt>${name}</dt><dd>${esc(value)}</dd>`:'';
 const by=id=>model.people[id]+' · '+id;
 const num=i=>String(i+1).padStart(2,'0');
 const storeKey=()=> 'pingrook.view.'+model.project;
 function remember(){
   if(!model)return;
   // Store navigation IDs only. Never store work, routes, queries or prompts.
   try{localStorage.setItem(storeKey(),JSON.stringify({stage,opened:[...opened],knownOnly,status}))}catch{}
 }
 function restore(){
   try{
     const view=JSON.parse(localStorage.getItem(storeKey()));
     if(!view||!stages.includes(view.stage))return;
     stage=view.stage;
     status=Object.hasOwn(labels,view.status)?view.status:'';
     knownOnly=view.knownOnly===true;
     if(Array.isArray(view.opened))opened=new Set(view.opened.filter(id=>model.items.has(id)));
   }catch{}
 }
 function collect(d){
   const plans=new Map(),items=new Map();
   const groups=d.stages.map((g,index)=>{
     const row={...g,code:g.id,name:g.title,n:num(index)};
     plans.set(row.id,row);
     items.set(row.id,row);
     row.steps=g.steps.map((s,i)=>{
       const step={...s,serial:num(i),num:s.id,subject:s.title,role:d.people[s.owner],
                  known:!!s.ideas?.length,label:labels[s.state],parent:g.id};
       items.set(s.id,step);
       return step
     });
     return row
   });
   const steps=groups.flatMap(g=>g.steps);
   return {...d,plans,items,groups,steps,accepted:d.done,known:steps.filter(s=>s.known)}
 }
 function topic(id){
   const item=model.items.get(id);
   if(!item)return;
   const isStage=model.plans.has(id);
   const owner=by(item.owner);
   const name=item.title+(isStage?'':' · v'+item.rev);
   const guarded=['paused','freezing','unconfirmed'].includes(model.status);
   const review=item.review;
   const gated=isStage?item.steps.some(s=>s.review):!!review;
   const terms=review?.plan;
   const executable=model.mode==='project'&&!guarded&&!gated&&['planned','revision','active'].includes(item.state);
   const purpose=guarded?L('保持暂停，只核对最后确认的状态和恢复条件。','Keep the hold. Check the last confirmed state and resume conditions only.'):
     ({later:L('只建议可独立验收的步骤，等我确认。','Suggest independently verifiable steps and wait.'),
       unknown:L('只核验已有实物、负责人与验收记录，不猜测完成。','Check the artifact, owner and acceptance record.'),
       blocked:L('只核对阻塞原因和解除条件。','Check the blocker and prerequisites only.'),
       done:L('只回看验收依据，不重启。','Inspect acceptance evidence only. Do not restart.'),
       review:L('核对本次交稿和验收依据，不预设通过。','Check this submission without assuming acceptance.'),
       revision:L('核对退修意见与最新交稿，旧稿仅供回看。','Check the revision request and the latest submission.'),
       planned:L('先核实前置、分工和本轮授权。','Check dependencies, responsibilities and current authorization.'),
       active:L('核实当前进展和下一步，避免重复执行。','Check progress and the next action without repeating work.')
     })[item.state];
   const lines=[
     L('项目','Project')+' · '+model.goal,
     L('请核对当前负责人','Check current owner')+' · '+owner,
     (isStage?L('阶段','Stage'):L('步骤','Step'))+' · '+name+' ['+id+'] · '+(labels[item.state]||L('尚未细分','To define')),
     item.check&&L('验收条件','Check')+' · '+item.check,
     !gated&&item.next&&L('原记录的下一步','Recorded next action')+' · '+item.next,
     review&&labels[review.signal]+' · '+L('方案','Plan')+' v'+terms.version+' · '+terms.scope,
     review?.ref&&L('核对来源','Check source')+' · v'+review.version+' · '+review.ref,
     terms?.question&&L('仅提请验证','Proposed check')+' · '+terms.question,
     terms&&terms.effort+' · '+terms.stop,
     gated&&L('逐项核对原决定、版本和停止点。已读、选向与内部验收均不能放行。','Check each original grant, version and stop. Reading, preference and internal acceptance grant no authority.'),
     item.ideas?.length&&L('请回看早期建议的来源，可保留或推翻。','Revisit the original suggestions and challenge them if needed.'),
     purpose,
     executable?L('请仅在已确认的范围内推进此项，到约定停止点就停。缺少批准或依据时，先回复缺口，不开工。','Proceed only within the confirmed scope to the agreed stop. If approval or evidence is missing, report the gap and wait.'):
       L('请先回复核对结果。此消息不授权派工、开工、验收或外发。','Report your findings first. No delegation, execution, acceptance or publication is authorized.')
   ];
   const target=Object.hasOwn(model.routes,item.owner)?model.routes[item.owner]:null;
   return {name,owner,prompt:lines.filter(Boolean).join('\n'),target}
 }
 function launcher(id){
   const t=topic(id);
   if(!t)return '';
   const isStage=stages.includes(id);
   return `<div class="launch${isStage?' launch-stage':''}" data-topic="${id}">
     <div class="launch-line">
      ${isStage?`<strong>${esc(t.name)} · ${esc(t.owner)}</strong>`:''}
      <button class="btn primary" data-preview="${id}" aria-expanded="false" aria-controls="draft-${id}">${L('预览启动语','Preview prompt')}</button>
      <span class="launch-help">${L('粘贴后请核对再发送','Review before sending')}</span>

     </div>
     <div id="draft-${id}" class="draft" hidden>
       <textarea readonly aria-label="${esc(t.name)}" rows="4">${esc(t.prompt)}</textarea>
       <div class="row wrap"><button class="btn" data-copy="${id}">${L('只复制','Copy')}</button>
        ${t.target?`<button class="btn primary" data-launch="${id}">${L('复制并打开对话','Copy and open chat')} ↗</button>
          <button class="btn" data-target="${id}">${L('只打开对话','Open chat only')} ↗</button>`:''}
        <small>${t.target?esc(t.owner)+' · '+esc(t.target.split('/')[2])+' · '+L('只打开，不会代发。','No automatic sending.'):
        L('未绑定对话。请手动打开「','No link. Open “')+esc(t.owner)+L('」的已核实对话，粘贴并确认。','” in your host, paste and confirm.')}</small></div>
     </div>
     <small class="copy-status" role="status"></small>
   </div>`
 }
 function reveal(box,open){
   const preview=box.querySelector('[data-preview]');
   box.querySelector('.draft').hidden=!open;
   preview.textContent=open?L('收起启动语','Hide prompt'):L('预览启动语','Preview prompt');
   preview.setAttribute('aria-expanded',String(open))
 }
 async function launch(button,id,go){
   const box=button.closest('.launch'),t=topic(id);
   const status=box.querySelector('.copy-status'),area=box.querySelector('textarea');
   if(!t||!box.isConnected)return;
   if(!await current()||!box.isConnected){
     status.textContent=L('数据有变，请先核实新版。','Review the updated record first.');return
   }
   if(go&&!t.target)return;
   area.value=t.prompt;
   try{
     await navigator.clipboard.writeText(t.prompt);
   }catch{
     reveal(box,true);area.focus();area.select();
     status.textContent=L('已选中文字，请按 Ctrl+C 或使用系统复制，再手动打开对话。','Text selected. Copy manually and open the verified conversation.');
     return
   }
   const now=topic(id);
   if(!await current()||!box.isConnected||now?.target!==t.target||now?.prompt!==t.prompt){
     node('launchNotice').hidden=false;return
   }
   status.textContent=L('已复制。请到负责人的对话粘贴，核对后自行发送。','Copied. Paste into the correct chat, check and send manually.');
   if(go){
     reveal(box,true);
     visit(t.target,status)
   }
 }
 function refreshFilter(){
   const pinned=node('stepBar').getBoundingClientRect().top<=1;
   stepList();remember();
   if(pinned)node('stepRows').scrollIntoView({block:'start'})
 }
 function meter(steps){
   if(!steps.length)return '';
   const bars=steps.map(s=>
     `<i data-state="${s.state}" title="${esc(s.subject+' · '+s.label)}"></i>`).join('');
   return `<div class="step-bar" role="img" aria-label="${steps.filter(passed).length} / ${steps.length}"><span class="slice">${bars}</span></div>`
 }

 function stageTrack(){
   const nav=`<nav class="stage-track" aria-label="${L('切换阶段','Stages')}">${stages.filter(code=>model.plans.get(code).steps.length).map(code=>{
     const row=model.plans.get(code),selected=stage===code;
     return `<button class="stage" data-stage="${code}" aria-pressed="${selected}">
       <span class="stage-top"><b class="roman">${row.n}</b>${badge(row)}</span>
       <span>${esc(row.name)}</span>${meter(row.steps)}
       <small>${row.done} / ${row.steps.length} ${labels.done}${row.ideas?.length||row.steps.some(s=>s.known)?L(' · 已有规划',' · Ideas'):''}</small></button>`
   }).join('')}</nav>`
   const later=model.groups.filter(g=>!g.steps.length);
   return nav+(later.length?`<div class="later">${L('尚未细分 · 不计入进度','Not broken down · excluded')}
     ${later.map(g=>`<button data-stage="${g.id}" aria-pressed="${stage===g.id}">${g.n}　${esc(g.title)}${g.ideas?.length?L(' · 已有规划',' · Ideas'):''} ›</button>`).join('')}</div>`:'')
 }

 function tally(){
   const counts=new Map();
   for(const s of model.steps)counts.set(s.state,(counts.get(s.state)||0)+1);
   return Object.keys(labels).filter(k=>counts.has(k)).map(k=>
     `<span class="tally" data-state="${k}">${labels[k]}<b>${counts.get(k)||0}</b></span>`).join('')
 }

 function ideas(item){
   return (item.ideas||[]).map(note=>{
     const src=model.items.get(note.from),c=note.decision;
     const decision=c?(c.verdict==='keep'?L('保留','Kept'):L('推翻','Rejected'))+' · '+by(c.by)+' · '+c.reason:
       L('到此步骤再审，可推翻。','Revisit here. Open to challenge.');
     return `<div class="idea"><b>${L('早期建议','Earlier suggestion')}</b><p>${esc(note.text)}</p>
      <small>${L('来源','From')} <button class="related" data-related="${src.id}">${esc(src.title)} ↗</button> · ${esc(note.ref)}</small>
      <small>${esc(decision)}</small></div>`
   }).join('')
 }
 function decisions(s){
   const r=s.review;
   if(!r)return '';
   const p=r.plan,result=r.result;
   return field(L('方案范围','Plan scope'),'v'+p.version+' · '+p.scope)+
     field(L('偏好','Preference'),s.preference)+field(L('纸面推演','Prediction'),s.paper)+
     field(L('待证问题','Question'),p.question)+field(L('代价与停止点','Cost and stop'),p.effort+' · '+p.stop)+
     field(L('用户决定','User decision'),labels[r.signal]+(r.choice?' · '+r.choice:''))+
     field(r.signal==='stale'?L('历史记录','History'):L('决定出处','Decision source'),
       r.ref&&'v'+r.version+' · '+r.via+' · '+r.ref)+
     (result?field(L('实测','Observed'),labels[result.verdict]+' · '+result.observed+' · '+result.ref)+
       field(L('仍未证实','Still unknown'),result.unknown):'')
 }
 function evidence(s){
   return `<div class="evidence"><dl>
     ${field(L('负责人','Owner'),by(s.owner))}
     ${field(L('稿次','Revision'),'v'+s.rev)}
     ${field(L('验收条件','Check'),s.check)}
     ${field(L('依据','Evidence'),s.evidence||L('尚无可核实记录','No evidence yet'))}
     ${s.accept?field(L('内部验收人','Reviewer'),by(s.accept.by)):''}
     ${decisions(s)}
     ${field(s.review?L('原定下一步','Proposed next'):L('下一步','Next'),s.next)}</dl>${ideas(s)}${launcher(s.id)}</div>`
 }
 function overview(row){
   const next=row.steps.find(s=>!passed(s));
   return `<aside class="side"><div class="panel overview">
     <span class="eyebrow">${L('阶段','Stage')} ${row.n} · ${labels[row.state]||L('尚未细分','To define')}</span>
     <h2>${esc(row.title)}</h2>
     <dl>${field(L('阶段负责人','Stage owner'),by(row.owner))}
     ${field(L('下一步','Next'),row.next||next?.next||L('本阶段步骤已验收。','All steps accepted.'))}</dl>
     ${ideas(row)}</div></aside>`
 }
 function showStage(){
   const row=model.plans.get(stage);
   node('stageTrack').innerHTML=stageTrack();
   node('launchStage').innerHTML=launcher(stage);
   node('stageBody').innerHTML=`<div class="layout">${overview(row)}${row.steps.length?controls():
     `<section class="panel empty">${L('尚未拆分验收步骤。已有建议将留在本阶段，等待复核。','No steps defined. Review suggestions before defining checks.')}</section>`}</div>`;
   if(row.steps.length)stepList();
   remember()
 }
 function drawLaunch(){
   const {mode,goal,accepted,steps}=model;
   const states={open:L('项目记录','Project record'),paused:L('已暂停','Paused'),new:L('未启动','Not started'),
     done:L('已结单','Closed'),freezing:L('正在暂停','Stopping'),unconfirmed:L('待核实','Unconfirmed'),
     running:L('上次记录为运行中','Last seen running')};
   node('mode').textContent=({run:L('离线演练','Local run'),example:L('虚构示例','Example'),project:L('项目数据','Project')})[mode];
   node('brand').textContent=L('信鸦工作台','Workspace');
   node('hero').innerHTML=`<div><div class="eyebrow">${states[model.status]} · ${stages.length} ${L('个阶段','stages')}${model.reason?'　'+esc(model.reason):''}</div>
      <h1>${esc(goal)}</h1><div class="counts">${tally()}</div></div>
      <div class="summary"><div class="score"><strong>${accepted}</strong> / <b>${steps.length}</b>${L('内部验收通过','internally accepted')}</div>
      ${meter(steps)}<div class="eyebrow">${L('只统计已拆分步骤，每格一项','Defined steps only · one mark per step')}</div></div>`;
   node('footer').textContent=L('每 2 秒检查本地记录。页面只读，复制、跳转不会派工或验收。','Local record checked every 2 seconds. Read only. Copying or navigating never assigns or approves work.');
   node('apply').textContent=L('查看更新','View changes');
   node('launchNotice').textContent=L('记录有变，请核对最新内容后再复制。','Record changed. Check it before copying again.');
   node('process').hidden=false
 }
 function marks(s){
   const r=s.review;
   if(!r)return [];
   return [r.signal,r.plan.question&&'validation',r.result?.verdict].filter(Boolean)
 }
 function stepRow(s){
   const assigned=s.role;
   return `<details class="process-step" id="step-${s.num}" data-step="${s.num}" data-state="${s.state}" ${opened.has(s.num)?'open':''}>
    <summary><span class="serial">${s.serial}</span><span class="label">${esc(s.subject)}${s.known?` <span class="known-mark">${icon('book')}${L('已有规划','Idea')}</span>`:''}
     ${s.review?`<span class="decision-badges">${marks(s).map(state=>badge({state})).join('')}</span>`:''}</span>
    <span class="assignment">${esc(assigned)}</span>${badge(s)}${caret()}</summary>${evidence(s)}</details>`
 }

 function stepList(){
   let found=0;
   const list=model.groups.map(g=>{
     if(stage!==g.code)return '';
     const rows=g.steps.filter(s=>(!knownOnly||s.known)&&(!status||s.state===status||marks(s).includes(status))&&(!query||
       [s.id,s.title,s.role,s.owner,s.check,s.label,s.evidence,s.next,s.preference,s.paper,
         ...marks(s).map(k=>labels[k]),s.review?.ref,s.review?.choice,s.review?.plan.question,
         s.review?.plan.scope,s.review?.result?.observed,s.review?.result?.unknown,
         ...(s.ideas||[]).map(e=>e.text+' '+e.ref)].join(' ').toLowerCase().includes(query)));
     if(!rows.length)return '';
     found+=rows.length;
     return `<section><div class="section-head"><b class="group-id">${g.n}</b><h3>${esc(g.name)}</h3>
        <small>${g.steps.filter(passed).length} / ${g.steps.length} ${labels.done}</small></div>${rows.map(stepRow).join('')}</section>`
   }).join('');
   node('stepCount').textContent=found;
   if(node('knownFilter')){
     node('knownFilter').setAttribute('aria-pressed',String(knownOnly));
     node('knownFilter').textContent=L('已有规划','With ideas')+(knownOnly?' ×':'')
   }
   node('stepRows').innerHTML=list||`<div class="empty">${L('没有匹配项','No matches')}　<button class="blue" data-reset-steps>${L('清除筛选','Clear filters')}</button></div>`;

 }
 function controls(){
   const knownButton=()=>'<button class="known-filter" id="knownFilter"></button>';
   const options=group=>Object.entries(group).map(([k,v])=>
     `<option value="${k}" ${status===k?'selected':''}>${v}</option>`).join('');
   return `<section class="panel steps"><div id="stepBar"><div class="controls"><h2>${L('步骤','Steps')} <span class="numTag" id="stepCount"></span></h2>${knownButton()}
      <label class="row search">${icon('search')}<input aria-label="${L('查步骤或负责人','Find a step or owner')}" type="search" id="stepQuery" placeholder="${L('查步骤或负责人','Find a step or owner')}" value="${esc(query)}"></label>
      <select id="stepStatus" class="lookup" aria-label="${L('筛选步骤状态','Filter steps')}"><option value="">${L('全部状态','All states')}</option>
       <optgroup label="${L('工作进度','Work')}">${options(work)}</optgroup>
       ${model.steps.some(s=>s.review)?`<optgroup label="${L('用户决定与验证','Decision and check')}">${options(signals)}</optgroup>`:''}
      </select></div>
     </div>
     <div id="stepRows"></div></section>`
 }
 function update(d){
   const key=JSON.stringify(d);

   if(signature===key)return;
   signature=key;
   const active=document.activeElement;
   const focus=active?.id;
   const old=node('process');
   const previews=Array.from(old.querySelectorAll('.draft:not([hidden])'),e=>e.parentElement.dataset.topic);
   const first=!model;
   const anchor=Array.from(old.querySelectorAll('.process-step')).find(n=>n.getBoundingClientRect().bottom>(node('stepBar')?.offsetHeight||0));
   const y=anchor?.getBoundingClientRect().top;
   const selection=focus==='stepQuery'?[active.selectionStart,active.selectionEnd]:null;
   const scroll=window.scrollY;
   language=d.locale;
   document.documentElement.lang=language;
   work={done:L('内部验收','Team pass'),active:L('进行中','Active'),review:L('待复核','Review'),
           revision:L('待修订','Revision'),blocked:L('受阻','Blocked'),planned:L('未启动','Planned'),
           unknown:L('待核实','Unverified')};
   signals={read:L('仅已读','Read only'),direction:L('已选方向','Direction chosen'),
     approved:L('明确批准','Approved'),sample:L('仅批试样','Sample only'),
     pending:L('待明确批准','Approval pending'),stale:L('旧决定失效','Superseded'),
     withdrawn:L('已撤回','Withdrawn'),validation:L('最小验证','Small check'),
     supported:L('本次支持','Supported'),failed:L('未通过','Failed'),unclear:L('尚无定论','Inconclusive')};
   labels={...work,...signals};
   model=collect(d);
   if(!model.steps.some(s=>s.review)){
     for(const key of Object.keys(signals))delete labels[key];
     if(!Object.hasOwn(labels,status))status=''
   }
   stages=[...model.plans.keys()];
   if(first)restore();
   if(!model.plans.has(stage)){
     stage=model.groups.find(g=>['active','review','revision'].includes(g.state))?.id||
           model.groups.find(g=>g.state!=='done')?.id||stages[0]
   }
   drawLaunch();

   showStage();
   for(const id of previews){const draft=node('draft-'+id);if(draft)reveal(draft.parentElement,true)}

   if(focus&&node(focus)&&!active.isConnected)node(focus).focus({preventScroll:true});
   if(selection&&node(focus))node(focus).setSelectionRange(...selection);
   const step=active?.closest('[data-step]')?.dataset.step;
   if(step)node('step-'+step)?.querySelector('summary').focus({preventScroll:true});
   if(anchor&&node(anchor.id))window.scrollBy(0,node(anchor.id).getBoundingClientRect().top-y);
   else window.scrollTo(0,scroll)
 }
 function jumpTo(id){
   const item=model.items.get(id);
   if(!item)return;
   stage=item.parent||id;
   if(item.parent)opened.add(id);
   status=query='';knownOnly=false;
   showStage();
   const target=item.parent?node('step-'+id):node('stageTrack');
   target.scrollIntoView({block:'center'})
 }
 function visit(url,feedback){
   if(!url)return;
   const a=document.createElement('a');
   a.href=url;a.rel='noopener noreferrer';a.target='_blank';
   a.click();
   feedback.textContent+=L(' 若未打开，请按负责人手动查找对话。',' If blocked, locate the owner manually.')
 }
 function reading(){
   return node('process').querySelector('details[open],.launch-stage .draft:not([hidden])')||
     document.activeElement?.matches('#stepQuery,#stepStatus,textarea')||
     String(window.getSelection()).length
 }
 function receive(d,force=false){
   const changed=signature!==JSON.stringify(d);
   if(changed&&model&&!force&&reading()){
     pending=d;
     const previous=model.items;
     const ownerChanged=d.stages.flatMap(g=>[g,...g.steps]).some(s=>
       previous.has(s.id)&&previous.get(s.id).owner!==s.owner)||
       JSON.stringify(d.people)!==JSON.stringify(model.people)||
       JSON.stringify(d.routes)!==JSON.stringify(model.routes);
     const stopped=['paused','freezing','unconfirmed'].includes(d.status);
     node('notice').textContent=stopped?L('暂停或状态异常，当前仍显示旧记录。','Paused or uncertain. Showing an older record.'):
       ownerChanged?L('负责人或对话已变，请核对。','Owner or route changed. Verify it.'):
       L('有新记录，已保留你正在看的内容。','New records. Your current view is held.');
   }else{
     pending=null;
     if(changed)update(d)
   }
   node('pending').hidden=!pending;
   node('warn').hidden=true;
   node('sync').textContent=L('已检查 ','Checked ')+new Date().toLocaleTimeString('en-GB');
   document.querySelectorAll('[data-copy],[data-launch],[data-target]').forEach(b=>b.disabled=!!pending)
 }
 function poll(){
   if(request)return request;
   request=(async()=>{
     try{
       const res=await fetch('data',{cache:'no-store',signal:AbortSignal.timeout(5000)});
       if(!res.ok)throw new Error();
       receive(await res.json())
     }catch{
       node('warn').hidden=false;
       node('warn').textContent=L('无法核实当前状态。保留上次画面，复制和跳转已暂停。','Cannot verify current record. Last view held. Copy and navigation paused.');
       node('pending').hidden=true;
       document.querySelectorAll('[data-copy],[data-launch],[data-target]').forEach(b=>b.disabled=true)
     }finally{request=null}
   })();
   return request
 }
 async function current(){
   if(request)await request;
   await poll();
   return !pending&&node('warn').hidden
 }
 node('poll').onclick=poll;
 node('apply').onclick=async()=>{
   await poll();
   if(pending&&node('warn').hidden){receive(pending,true);node('launchNotice').hidden=true}
 };
 node('process').addEventListener('toggle',e=>{
   const item=e.target;
   if(!item.dataset.step||!item.isConnected)return;
   if(item.open)opened.add(item.dataset.step);else opened.delete(item.dataset.step);
   remember()
 },true);
 node('process').addEventListener('click',async e=>{
   const b=e.target.closest('button');
   if(!b||!model)return;
   const key=b.dataset;
   if(key.target){
     const box=b.closest('.launch'),t=topic(key.target);
     if(await current()&&box.isConnected)visit(t.target,box.querySelector('.copy-status'));
     else node('launchNotice').hidden=false;
   }
   if(key.preview){const box=b.closest('.launch');reveal(box,box.querySelector('.draft').hidden)}
   if(key.launch||key.copy)launch(b,key.launch||key.copy,!!key.launch);

   if(key.related)jumpTo(key.related);
   if(b.id==='knownFilter'){knownOnly=!knownOnly;refreshFilter()}
   if(key.stage){
     if(key.stage!==stage){status=query='';knownOnly=false}
     stage=key.stage;showStage();
     const target=node('stageTrack').querySelector('[aria-pressed=true]');
     target.focus({preventScroll:true});
     if(target.getBoundingClientRect().top<0)target.scrollIntoView({block:'start'})
   }

   if('resetSteps' in key){query=status='';knownOnly=false;showStage();node('stepQuery').focus({preventScroll:true})}
 });
 node('process').addEventListener('change',event=>{
   if(event.target.id==='stepStatus'){status=event.target.value;refreshFilter()}
 });
 node('process').addEventListener('input',event=>{
   if(event.target.id==='stepQuery'){query=event.target.value.trim().toLowerCase();refreshFilter()}
 });
 poll();
 window.setInterval(poll,2000)
})();
