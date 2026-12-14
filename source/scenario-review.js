// Runs in app.js scope. Each alternative starts with a detached copy of resolved values.
function scenarioRows(base, candidate) {
 const key=m=>JSON.stringify([m.label,m.unit||'']);
 return base.map(m=>{
  const matches=candidate.filter(n=>key(n)===key(m));
  const n=matches.length===1 && base.filter(x=>key(x)===key(m)).length===1?matches[0]:null;
  const d=n&&Number.isFinite(n.value)&&Number.isFinite(m.value)?n.value-m.value:null;
  const delta=Number.isFinite(d)?d:null;
  return {m,n,delta,pct:delta!==null&&m.value!==0?100*(delta/Math.abs(m.value)):null};
 });
}
function scenarioFields(w){
 if(!w||w.kind!=='engineering'||w.stale||!w.raw||[201,204].includes(+w.toolId)||!A.defs[w.toolId]||w.pipingWorkflow)return [];
 try{return A.inputs(w.toolId,w.raw).filter(f=>f.type==='number'&&
  typeof w.raw[f.name]!=='boolean' && String(w.raw[f.name]??'').trim()!=='' && Number.isFinite(Number(w.raw[f.name])));}
 catch{return [];}
}
function scenarioReview(id){
 const w=M.record(id),fields=scenarioFields(w);
 if(!fields.length)return toast('Recalculate a numeric function first.');
 const original=M.clone(w.raw),base=M.clone(w.result),revision=w.revision;
 const label=f=>f.label+(f.unit?' · '+f.unit:'');
 const number=v=>Number.isFinite(v)?String(+v.toPrecision(9)):String(v??'—');
 const signed=v=>Number.isFinite(v)?(v>0?'+':'')+number(v):'—';
 const notes=r=>(r.warnings||[]).map(t=>'<p class="case-warning">'+h(t)+'</p>').join('');
 const rows=(r)=>scenarioRows(base.metrics,r.metrics).map(({m,n,delta,pct})=>
  '<section><strong>'+h(m.label)+' '+h(m.unit||'')+'</strong><div class="case-values"><span>'+h(number(m.value))+'</span><b>'+h(number(n?.value))+'</b><span>'+signed(delta)+'<small>'+(Number.isFinite(pct)?signed(pct)+'%':delta!==null?'Zero baseline':'No comparable value')+'</small></span></div></section>').join('');
 const peers=M.db.works.filter(p=>p.id!==id&&p.toolId===w.toolId&&scenarioFields(p).length&&Object.keys(original).every(k=>fields.some(f=>f.name===k)||String(original[k])===String(p.raw[k])));
 modal('Compare scenarios','<div id="case-review"><strong>'+h(w.title)+'</strong> · revision '+h(revision||1)+
  '<p>Change one or more inputs to see the effect. The original stays intact. Linked and solved values are held as fixed inputs.</p>'+
  (peers.length?'<label class="field">Load numeric inputs from<select id="case-peer"><option value="">Choose saved work…</option>'+peers.map((p,i)=>'<option value="'+i+'">'+h(p.title)+' · '+h(p.id)+'</option>').join('')+'</select></label>':'')+
  '<div class="case-fields">'+fields.map((f,i)=>'<label class="field">'+h(label(f))+'<input data-case="'+i+'" inputmode="decimal" autocomplete="off" value="'+h(original[f.name])+'"><small>Original '+h(original[f.name])+'</small></label>').join('')+'</div>'+
  '<p id="case-status" role="status"></p><div id="case-output"></div>'+
  '<label class="field">Scenario name<input id="case-title" maxlength="120" value="'+h((w.title.slice(0,98)+' · alternative'))+'"></label>'+
  '<label class="field">Reason for change<textarea id="case-note" rows="2" maxlength="1000"></textarea></label>'+
  '<div class="dialog-actions"><button type="button" class="quiet-button" id="case-reset">Reset inputs</button><button type="button" class="quiet-button" id="case-report">Download comparison</button><button type="button" class="orange-button" id="case-save">Save as new work</button></div></div>');
 const inputs=$$('#case-review [data-case]'),output=$('#case-output'),status=$('#case-status'),save=$('#case-save'),report=$('#case-report');
 function refresh(){
  save.disabled=report.disabled=true;
  output.innerHTML='';
  try{
   if(M.record(id)!==w||w.stale||w.revision!==revision)throw Error('The original changed. Reopen this comparison.');
   const raw=M.clone(original),changes=[];
   inputs.forEach((el,i)=>{
    const f=fields[i],v=el.value.trim();
    if(!/^[+-]?(?:\d+\.?\d*|\.\d+)(?:e[+-]?\d+)?$/i.test(v)||!Number.isFinite(+v))throw Error('Enter a finite number for '+f.label+'.');
    if(+v!==Number(original[f.name])){
     raw[f.name]=typeof original[f.name]==='number'?+v:v;
     changes.push(label(f)+': '+original[f.name]+' → '+v);
    }
   });
   if(changes.length&&A.inputs(w.toolId,raw).map(f=>f.name).join('|')!==A.inputs(w.toolId,original).map(f=>f.name).join('|'))throw Error('This change requires different fields. Use the full calculator.');
   const result=changes.length?M.calculate(w.toolId,raw).result:base;
   if(!result.metrics?.length||result.metrics.some(m=>typeof m.value==='number'&&!Number.isFinite(m.value)))throw Error('No finite result for these inputs.');
   status.textContent=changes.length?changes.length+' input'+(changes.length===1?'':'s')+' changed · recalculated':'Edit a value to compare results.';
   output.innerHTML='<div class="case-values"><small>Original</small><small>Proposed</small><small>Change</small></div>'+rows(result)+
    '<details><summary>Inputs and method</summary>'+A.inputs(w.toolId,original).map(f=>'<p>'+h(label(f))+' · '+h(original[f.name])+' → '+h(raw[f.name])+'</p>').join('')+'<p>'+h(w.formula)+'</p><p>'+h(w.scope)+'</p></details>'+
    (base.warnings?.length?'<b>Original notes</b>'+notes(base):'')+(result.warnings?.length?'<b>Proposed notes</b>'+notes(result):'');
   save.disabled=report.disabled=!changes.length;
   return changes.length?{raw,changes}:null;
  }catch(e){status.textContent=e.message;return null;}
 }
 function fill(source){
  inputs.forEach((el,i)=>el.value=source[fields[i].name]??original[fields[i].name]);
  refresh();
 }
 inputs.forEach(el=>el.oninput=()=>{if(peer)peer.value='';refresh()});
 const peer=$('#case-peer');
 if(peer)peer.onchange=()=>fill(peer.value===''?original:peers[+peer.value].raw);
 $('#case-reset').onclick=()=>{if(peer)peer.value='';fill(original);};
 function details(){
  const data=refresh();if(!data)return;
  const title=$('#case-title').value.trim();
  if(!title){status.textContent='Name this scenario first.';return;}
  const note=['Compared with '+w.title+' ('+id+', revision '+(revision||1)+')',...data.changes,$('#case-note').value.trim()].join('\n');
  return {...data,title,note};
 }
 report.onclick=()=>{
  const d=details();if(!d)return;
  const html='<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>ACTCalc comparison</title><style>body{max-width:760px;margin:5% auto;padding:16px;font:16px/1.5 system-ui;color:#122632}pre{white-space:pre-wrap}section{border-bottom:1px solid #ccc;padding:12px 0;break-inside:avoid}.case-values{display:grid;grid-template-columns:repeat(3,1fr);overflow-wrap:anywhere}small{display:block}</style><b>ACTCalc / '+h(M.db.project)+'</b><h1>'+h(d.title)+'</h1><pre>'+h(d.note)+'</pre>'+output.innerHTML.replace('<details>','<details open>')+'<p>Fixed input comparison · percentage change uses the absolute original value.</p><pre>'+h(w.sources)+'</pre>';
  root.Exporter.download(new Blob([html],{type:'text/html;charset=utf-8'}),'ACTCalc-comparison.html');
 };
 save.onclick=()=>{
  const d=details();if(!d)return;
  try{
   const next=M.saveEngineering(w.toolId,d.raw);
   M.rename(next.id,d.title,d.note);next.saved=true;M.persist();
   closeModal();openWork(next.id);toast(M.storageOK?'Scenario saved and pinned':'Session only · download a backup');
  }catch(e){status.textContent=e.message;}
 };
 refresh();
}
