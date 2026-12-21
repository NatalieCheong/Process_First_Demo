/* Front end for the Process First showcase.
   With the Python server running, the invoices, checks and repairs are real.
   Opened as static files (for example on GitHub Pages) it uses a small scripted
   stand-in for the server, which returns the same response shape. */
(function(){
const $=id=>document.getElementById(id),RM=matchMedia('(prefers-reduced-motion: reduce)');
const el=(t,c,x)=>{const e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e};
let S=null,live=false,busy=false;

/* ---------- scripted stand-in for the server (static hosting only) ---------- */
const local=(function(){
  const QUESTIONS=[{"ask": "Which results do you re-check yourself before passing them on?", "shows": "A step that produces wrong results often enough to need a person", "answer": "\"Anything from Harbour Packaging, because they are on file twice and things get billed twice. And every quantity, because the two systems never match.\""}, {"ask": "What does this job need that exists only in your head?", "shows": "Knowledge the process depends on and an agent will never have", "answer": "\"Which suppliers bill above the agreed price. There are two of them. I just know to look.\""}, {"ask": "What goes wrong in the weeks you are away?", "shows": "A step that depends on one person being present", "answer": "\"New suppliers get paid without anyone confirming their bank details. I always phone them. Nobody else does.\""}],FINDINGS=[{"id": "dup", "q": 0, "title": "One supplier is on file twice", "work": "Fix the step", "detail": "Harbour Packaging has two supplier records, so the same delivery can be invoiced under both.", "act": "Merge the two supplier records", "done": "The two records are merged. A repeat invoice now shows up as a plain duplicate.", "rule": "Refuse an invoice if the same supplier has already billed that delivery."}, {"id": "qty", "q": 0, "title": "Two systems disagree on quantities", "work": "Make the data agree", "detail": "The accounts system shows the quantity invoiced. The purchasing system shows the quantity received. They often differ.", "act": "Make purchasing the source for quantities", "done": "Purchasing is now the one source for quantity received, and accounts follows it.", "rule": "Pay for the quantity received in the purchasing system, not the quantity invoiced."}, {"id": "price", "q": 1, "title": "Two suppliers need a second look", "work": "Write down what remains", "detail": "Two suppliers often bill above the agreed price. Only the clerk knows which two.", "act": "Write the price rule", "done": "The rule is written down and applies to every supplier, not just the two the clerk remembers.", "rule": "Compare each unit price with the agreed price list. Hold the invoice if it is higher."}, {"id": "bank", "q": 2, "title": "New suppliers are checked by phone, by one person", "work": "Make the step work without that person", "detail": "The clerk phones each new supplier to confirm its bank details. Nobody else does.", "act": "Add a \"bank details confirmed\" field", "done": "A supplier cannot be paid for the first time until the field is filled in, whoever is at work.", "rule": "Hold the first payment to a supplier until \"bank details confirmed\" is filled in."}],BASE=["Receive the invoice.", "Match it to a purchase order.", "Enter it in the accounts system.", "Pay it on the due date."];
  // What is wrong with each of the forty invoices, in order, and the value of each kind. Copied from the server's sample data.
  const KIND=[null,null,"bank",null,null,null,"price",null,null,"qty",null,null,null,null,null,"qty",null,null,null,null,null,"price",null,null,"bank",null,null,"price",null,null,"qty",null,null,null,null,null,"price","dup","dup","dup"];
  const VALUE={bank:990,price:2898,qty:2100,dup:900},COUNT={bank:2,price:4,qty:3,dup:3};
  let L,note;const init=()=>{L={asked:[false,false,false],fixed:[],away:false,last:null};note={text:'Start by running the month, or by asking the clerk the three questions.',warn:false}};init();
  const say=(text,warn)=>{note={text,warn:!!warn}};
  function status(){return JSON.parse(JSON.stringify({total:40,wrong:12,away:L.away,note,last:L.last,hidden:FINDINGS.filter(f=>!L.asked[f.q]).length,
    questions:QUESTIONS.map((q,i)=>({ask:q.ask,shows:q.shows,answer:L.asked[i]?q.answer:null})),
    findings:FINDINGS.filter(f=>L.asked[f.q]).map(f=>({id:f.id,title:f.title,work:f.work,detail:f.detail,act:f.act,done:f.done,fixed:L.fixed.includes(f.id)})),
    document:BASE.map(t=>({text:t,new:false})).concat(FINDINGS.filter(f=>L.fixed.includes(f.id)).map(f=>({text:f.rule,new:true}))),
    lanes:[['By hand',L.away?'A stand-in follows the written process':'The clerk checks from memory'],['Automated as it is','An agent follows the process as written today'],['Fixed, then automated','An agent follows the process with your repairs']].map(x=>({name:x[0],how:x[1]}))}))}
  function lane(catches,time){const items=KIND.map(k=>({wrong:!!k,caught:!!k&&catches(k)}));let value=0;Object.keys(COUNT).forEach(k=>{if(!catches(k))value+=VALUE[k]});
    return {handled:40,held:items.filter(i=>i.caught).length,wrong_paid:items.filter(i=>i.wrong&&!i.caught).length,wrong_value:value,held_in_error:0,time,items}}
  return function(path,b){if(path!=='status')note=null;
    if(path==='reset')init();
    if(path==='ask'){L.asked[b.question]=true;const f=FINDINGS.filter(f=>f.q===b.question).map(f=>f.title.toLowerCase());say('The clerk\'s answer points to '+(f.length>1?'two broken steps':'a broken step')+': '+f.join(', and ')+'.')}
    if(path==='repair'){L.fixed.push(b.finding);L.last=null;say(FINDINGS.find(f=>f.id===b.finding).done+' It is now part of the written process.')}
    if(path==='away'){L.away=!!b.away;L.last=null;say(L.away?'The clerk is away. A stand-in handles the invoices by following the written process, without the clerk\'s memory.':'The clerk is back at work.')}
    if(path==='run'){const fx=k=>L.fixed.includes(k);L.last=[lane(L.away?fx:()=>true,'About 4 hours'),lane(()=>false,'About 2 minutes'),lane(fx,'About 2 minutes')];const a=L.last[1].wrong_paid,c=L.last[2].wrong_paid;
      c===0?say('With every repair made, the automated process is as fast as before and pays no wrong invoice. Fix it first, then let it run.'):c===a?say('Automated as it is, the process paid '+a+' wrong invoices. Nothing looked broken and the work moved faster than ever. Your repaired lane is no better yet, because nothing has been repaired.',true):say('Automated as it is, the process paid '+a+' wrong invoices. With your repairs so far it paid '+c+'. Each repair closes one gap.',true)}
    return status()}
})();
async function api(path,body){
  if(!live)return local(path,body||{});
  const r=await fetch('api/'+path,path==='status'?undefined:{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body||{})});
  const j=await r.json();if(!r.ok)throw new Error(j.error||'Request failed');return j}

/* ------------------------------- rendering ------------------------------- */
const money=v=>v.toLocaleString('en-US',{minimumFractionDigits:2,maximumFractionDigits:2});
function say(n){if(!n)return;$('note').textContent=n.text;$('note').className='note-box'+(n.warn?' warn':'')}
function sync(){const fixed=S.findings.filter(f=>f.fixed).length;scene.set({names:S.lanes.map(l=>l.name),subs:['Slow, checked by a person','Fast, same steps, no memory','Fast, with what you have repaired'],strength:fixed/(S.findings.length+S.hidden),away:S.away})}
function render(){sync();const fixed=S.findings.filter(f=>f.fixed).length,all=S.findings.length+S.hidden;
  $('banner').textContent='';$('banner').appendChild(el('b','',(live?'Live. ':'Scripted demo. ')+'One process, handled three ways. '));
  $('banner').appendChild(document.createTextNode('A sample company pays '+S.total+' supplier invoices a month. The process works because one accounts clerk covers its broken steps from memory.'+(live?'':' No backend is connected, so this page follows a script.')));
  const qs=$('questions');qs.textContent='';
  S.questions.forEach((q,i)=>{const li=el('li');li.appendChild(el('b','',q.ask));li.appendChild(el('span','sub','What the answer shows: '+q.shows.charAt(0).toLowerCase()+q.shows.slice(1)+'.'));
    if(q.answer)li.appendChild(el('p','answer',q.answer));else{const b=el('button','ghost','Ask the accounts clerk');b.type='button';b.disabled=busy;b.onclick=()=>go('ask',{question:i});li.appendChild(b)}
    qs.appendChild(li)});
  const fs=$('findings');fs.textContent='';
  if(!S.findings.length)fs.appendChild(el('li','note','Nothing found yet. The broken steps are not on any dashboard. Ask the person who runs the process.'));
  S.findings.forEach(f=>{const li=el('li'),row=el('div','row');row.appendChild(el('b','',f.title));row.appendChild(el('span','chip '+(f.fixed?'ran':'bad'),f.fixed?'Repaired':'Broken'));li.appendChild(row);
    li.appendChild(el('span','sub',f.fixed?f.done:f.detail));li.appendChild(el('span','work',f.work));
    if(!f.fixed){const b=el('button','approve',f.act);b.type='button';b.disabled=busy;b.onclick=()=>go('repair',{finding:f.id});li.appendChild(b)}
    fs.appendChild(li)});
  const doc=$('doc');doc.textContent='';S.document.forEach(d=>doc.appendChild(el('li',d.new?'new':'',d.text)));
  $('doc-sub').textContent=fixed?'What an agent is given to follow, including what you have added':'What an agent is given to follow today';
  $('found').textContent=S.findings.length+' of '+all+' broken steps found · '+fixed+' repaired';
  $('away').setAttribute('aria-pressed',S.away);$('away').textContent=S.away?'The clerk is away this month':'The clerk is at work this month';
  ['run','away','restart'].forEach(id=>$(id).disabled=busy);
  const tb=$('results');tb.textContent='';
  S.lanes.forEach((r,l)=>{const tr=el('tr'),th=el('th');th.scope='row';th.appendChild(el('b','',r.name));th.appendChild(el('span','sub',r.how));tr.appendChild(th);
    const d=!busy&&S.last&&S.last[l];[d?String(d.handled):'\u2013',d?d.time:'\u2013',d?String(d.held):'\u2013'].forEach(v=>tr.appendChild(el('td','',v)));
    const td=el('td');if(d){td.appendChild(el('span','chip '+(d.wrong_paid?'bad':'ran'),d.wrong_paid?d.wrong_paid+' wrong paid':'None'));if(d.wrong_paid)td.appendChild(el('span','sub','Invoices worth '+money(d.wrong_value)))}else td.textContent='\u2013';tr.appendChild(td);tb.appendChild(tr)})}
function play(){busy=true;render();
  const speeds=[0.22,0.6,0.6],gaps=[0.2,0.09,0.09],items=[];
  S.last.forEach((lane,l)=>lane.items.forEach((it,n)=>items.push({lane:l,wrong:it.wrong,caught:it.caught,at:n*gaps[l],speed:speeds[l]})));
  scene.play(items);
  setTimeout(()=>{busy=false;say(S.note);render()},RM.matches?50:(S.total*gaps[0]+2/speeds[0])*1000+400)}
/* Every change that affects the outcome runs the month again, so the view always shows the result of what you just did. */
async function go(path,body){if(busy)return;let next,first=null;
  try{next=await api(path,body);
    if(path==='repair'||path==='away'||path==='reset'){first=next.note;if(path!=='reset')next=await api('run')}
  }catch(e){say({text:e.message,warn:true});return}
  S=next;
  if(path==='ask'||path==='reset'){if(path==='reset')scene.clear();say(S.note);render();return}
  say({text:(first?first.text+' ':'')+'Running '+S.total+' invoices through all three lanes'+(first?' again to show the effect.':'. '+S.wrong+' of them are wrong in some way.')});
  play()}
$('run').onclick=()=>go('run');$('away').onclick=()=>go('away',{away:!S.away});$('restart').onclick=()=>go('reset');
fetch('api/status').then(r=>r.ok?r.json():Promise.reject()).then(s=>{live=true;S=s}).catch(()=>{S=local('status')}).then(()=>{say(S.note||{text:'Start by running the month, or by asking the clerk the three questions.'});render()});
})();
