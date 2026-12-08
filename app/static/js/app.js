const $=id=>document.getElementById(id);
const tabs=[['dash','Dashboard'],['elem','Elements & Beam'],['scan','Failure Scanner'],['reg_','Register & Trends'],['rep','Daily Report'],['lib','Failure Guide'],['chk','Compliance']];
$('nav').innerHTML=tabs.map(t=>`<button id="b_${t[0]}" onclick="go('${t[0]}')">${t[1]}</button>`).join('');
let S=JSON.parse(localStorage.getItem('ss_settings')||'{"proj":"","insp":"","reg":"","tok":""}'),FAIL=[],CHK={};const F=id=>FAIL.find(f=>f.id==id);
const esc=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
async function api(path,opt={}){opt.headers=Object.assign({},opt.headers,S.tok?{'X-Token':S.tok}:{});const r=await fetch(path,opt);if(!r.ok){let m=r.statusText;try{m=(await r.json()).error||m}catch(e){}throw new Error(m)}return r}
const J=async(p,o)=>(await api(p,o)).json();const post=(p,b)=>J(p,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(b)});
const tq=p=>S.tok?p+(p.includes('?')?'&':'?')+'token='+encodeURIComponent(S.tok):p;
function go(id){document.querySelectorAll('section').forEach(s=>s.classList.toggle('on',s.id==id));tabs.forEach(t=>$('b_'+t[0]).classList.toggle('on',t[0]==id));
 ({dash,elem:loadElems,reg_:()=>{renderReg();fillEls()},lib:renderLib,chk:renderChk}[id]||(()=>{}))()}
function saveSettings(){S={proj:$('proj').value,insp:$('insp').value,reg:$('reg').value,tok:$('tok').value};localStorage.setItem('ss_settings',JSON.stringify(S));alert('Saved')}
function dlf(p){location.href=tq(p)}
// ---------- dashboard
async function dash(){['proj','insp','reg','tok'].forEach(k=>$(k).value=S[k]||'');
 try{const s=await J('/api/stats'),h=await J('/api/health');$('kpis').innerHTML=[['Total findings',s.total],['Open',s.open],['Critical',s.critical],['High',s.high],['Overdue',s.overdue]].map(k=>`<div class="card"><div>${k[0]}</div><div class="kpi">${k[1]}</div></div>`).join('');
 $('eng').textContent=` Engines: vision ✔ · YOLOv8 ${h.yolo_weights?'✔':'✘ (no weights)'} · AI ${h.ai_configured?'✔':'✘ (no key)'}`;
 const l=(await J('/api/findings')).filter(x=>x.status!='Closed'&&['Critical','High'].includes(x.risk));$('dashList').innerHTML=l.map(x=>`<p><span class="badge ${x.risk}">${x.risk}</span> <b>${x.no}</b> ${esc(x.element)} – ${x.types.map(t=>F(t)?.name).join(', ')} – ${esc(x.action)}</p>`).join('')||'None'}catch(e){$('kpis').innerHTML='<div class="warn">Server unreachable: '+esc(e.message)+'</div>'}
 const q=getQ();$('queueInfo').style.display=q.length?'block':'none';$('queueInfo').textContent=q.length+' finding(s) queued offline – will sync when online.'}
// ---------- elements & beam
async function calcBeam(){const g=k=>+$(k).value;try{const r=await post('/api/calc/beam',{element:$('calcEl').value,element_type:$('calcType').value,L:g('L'),w:g('w'),P:g('P'),a:g('a'),b:g('bb'),h:g('hh'),E:g('E'),limit:g('fy'),defl_div:g('dl')});
 $('calcOut').innerHTML=`<div class="grid"><div class="card">R1 ${r.R1.toFixed(2)} kN<br>R2 ${r.R2.toFixed(2)} kN</div><div class="card">Mmax ${r.Mmax.toFixed(2)} kN·m<br>Vmax ${r.Vmax.toFixed(2)} kN</div><div class="card">σ ${r.sigma.toFixed(2)} MPa<br>τ ${r.tau.toFixed(2)} MPa</div><div class="card">Deflection ${r.deflection.toFixed(2)} mm / limit ${r.deflection_limit.toFixed(1)} ${r.deflection_ok?'✅':'❌'}</div><div class="card">Safety factor<br><span class="kpi">${r.sf.toFixed(2)}</span> <span class="badge ${r.sf<1.5?'Critical':r.sf<2?'Medium':'Low'}">${r.sf<1.5?'Below 1.5':r.sf<2?'Marginal':'OK'}</span></div></div>${r.saved_to?'<p class="conf">Saved to element '+esc(r.saved_to)+'</p>':''}`;
 $('chartImg').src=r.chart;$('stressImg').src=r.stress_chart;loadElems()}catch(e){alert(e.message)}}
async function loadElems(){try{const e=await J('/api/elements');$('elList').innerHTML=e.map(x=>`<option value="${esc(x.code)}">`).join('');
 $('elemList').innerHTML='<table><tr><th>Element</th><th>Type</th><th>SF</th><th>Findings</th><th></th></tr>'+e.map(x=>`<tr><td>${esc(x.code)}</td><td>${x.type}</td><td>${x.sf?x.sf.toFixed(2):'—'}</td><td>${x.findings}</td><td><button class="s" onclick="showEl('${esc(x.code)}')">History / QR</button></td></tr>`).join('')+'</table>'}catch(e){}}
async function showEl(c){const e=await J('/api/elements/'+encodeURIComponent(c));go('elem');$('elemDetail').innerHTML=`<div class="card"><h3>${esc(c)} <span class="conf">${e.type}</span></h3><div class="two"><div><img src="${tq('/api/elements/'+encodeURIComponent(c)+'/qr.png')}" width="160"><br><span class="conf">Print &amp; stick this QR on the element</span></div><img class="full" src="${tq('/api/elements/'+encodeURIComponent(c)+'/trend.png')}"></div>
<h4>Calculations</h4>${e.calcs.map(x=>`<p>${x.created.slice(0,16)} – SF ${x.sf.toFixed(2)}</p>`).join('')||'None'}<h4>Findings</h4>${e.findings.map(f=>`<p><span class="badge ${f.risk}">${f.risk}</span> ${f.no} ${f.types.map(t=>F(t)?.name).join(', ')} ${f.width_mm??''} mm – ${f.status}</p>`).join('')||'None'}</div>`;scrollTo(0,document.body.scrollHeight)}
// ---------- scanner
let items=[],cur=-1;const cv=$('img'),g=cv.getContext('2d'),sg=$('sig'),sc=sg.getContext('2d');let dn=false;
sg.onpointerdown=e=>{dn=true;sc.beginPath();const r=sg.getBoundingClientRect();sc.moveTo(e.clientX-r.left,e.clientY-r.top)};sg.onpointermove=e=>{if(!dn)return;const r=sg.getBoundingClientRect();sc.lineTo(e.clientX-r.left,e.clientY-r.top);sc.stroke()};onpointerup=()=>dn=false;
function addFiles(inp){[...inp.files].forEach(f=>{const fr=new FileReader();fr.onload=e=>{const im=new Image();im.onload=()=>{const k=Math.min(1,900/Math.max(im.width,im.height)),c=document.createElement('canvas');c.width=Math.round(im.width*k);c.height=Math.round(im.height*k);c.getContext('2d').drawImage(im,0,0,c.width,c.height);
 items.push({im,url:c.toDataURL('image/jpeg',.85),pts:{ref:[],w:[],len:[]},f:{el:'',et:'Beam',grow:'',wx:'',ld:'',asg:'',dead:'',notes:'',types:[]},M:{},scale:null,gps:null,saved:null,det:null});if(cur<0)select(0);else strip()};im.src=e.target.result};fr.readAsDataURL(f)});getGPS();inp.value=''}
const label=i=>items[i].saved||('#'+(i+1));
function strip(){$('strip').innerHTML=items.map((it,i)=>`<div class="${i==cur?'on':''}" onclick="select(${i})"><b>${it.saved?it.saved.slice(-3)+' ✓':'#'+(i+1)}</b><img src="${it.url}"></div>`).join('')}
function sync(){if(cur<0)return;const f=items[cur].f;[['el','el'],['et','et'],['grow','grow'],['wx','wx'],['ld','ld'],['asg','asg'],['dead','dead'],['notes','notes']].forEach(([a,b])=>f[a]=$(b).value);f.types=[...document.querySelectorAll('#types input:checked')].map(c=>c.value)}
function select(i){sync();cur=i;const it=items[i];$('work').style.display=$('form').style.display='block';$('fno').textContent=label(i);cv.width=it.im.width*(it.url?1:1);const k=Math.min(1,900/Math.max(it.im.width,it.im.height));cv.width=Math.round(it.im.width*k);cv.height=Math.round(it.im.height*k);
 ['el','et','grow','wx','ld','asg','dead','notes'].forEach(x=>$(x).value=it.f[x]);$('types').innerHTML=FAIL.map(f=>`<label><input type="checkbox" value="${f.id}" ${it.f.types.includes(f.id)?'checked':''}> ${f.id} ${f.name}</label>`).join('');draw();measure();strip();$('advice').innerHTML=it.det?advice(it):'';
 $('annImg').style.display=it.ann?'block':'none';if(it.ann)$('annImg').src=it.ann}
function pos(e){const r=cv.getBoundingClientRect();return[(e.clientX-r.left)*cv.width/r.width,(e.clientY-r.top)*cv.height/r.height]}
cv.addEventListener('pointerdown',e=>{if(cur<0)return;const p=items[cur].pts,m=$('mode').value;if(m!='len'&&p[m].length>=2)p[m]=[];p[m].push(pos(e));draw();measure()});
const dist=(a,b)=>Math.hypot(a[0]-b[0],a[1]-b[1]);
function draw(){const it=items[cur];g.clearRect(0,0,cv.width,cv.height);g.drawImage(it.im,0,0,cv.width,cv.height);const L=(a,c,w)=>{g.strokeStyle=g.fillStyle=c;g.lineWidth=w;g.beginPath();a.forEach((p,i)=>i?g.lineTo(...p):g.moveTo(...p));g.stroke();a.forEach(p=>{g.beginPath();g.arc(p[0],p[1],3,0,7);g.fill()})};L(it.pts.ref,'#00e5ff',2);L(it.pts.w,'#ff2d2d',1.5);L(it.pts.len,'#ffd400',2)}
function resetMode(){items[cur].pts[$('mode').value]=[];draw();measure()}
function measure(){const it=items[cur],p=it.pts;it.scale=p.ref.length==2?+$('refmm').value/dist(p.ref[0],p.ref[1]):it.scale;
 if(it.scale&&p.w.length==2)it.M.wd=dist(p.w[0],p.w[1])*it.scale;if(it.scale&&p.len.length>1){let l=0;for(let i=1;i<p.len.length;i++)l+=dist(p.len[i-1],p.len[i]);it.M.ln=l*it.scale}
 $('meas').innerHTML=`<div class="card">Scale: ${it.scale?it.scale.toFixed(4)+' mm/px':'set reference (mode A)'}</div><div class="card">Width: <b>${it.M.wd!=null?(+it.M.wd).toFixed(2)+' mm':'—'}</b> ${it.M.src||''}</div><div class="card">Length: <b>${it.M.ln!=null?Math.round(it.M.ln)+' mm':'—'}</b></div>`}
function blobOf(it){return fetch(it.url).then(r=>r.blob())}
async function detect1(i=cur){const it=items[i];sync();if(!it.scale)return alert('Set the reference scale first (mode A) for mm measurements');
 const fd=new FormData();fd.append('image',await blobOf(it),'p.jpg');fd.append('mm_per_px',it.scale||'');fd.append('element_type',it.f.et);
 try{const r=await J('/api/detect',{method:'POST',body:fd});it.det=r;it.ann=tq(r.annotated);if(r.width_mm!=null&&!it.pts.w.length){it.M.wd=r.width_mm;it.M.src='(auto)'}if(r.length_mm!=null&&it.pts.len.length<2)it.M.ln=r.length_mm;
 it.f.types=[...new Set([...it.f.types,...r.suggestions.filter(s=>s.score>=.5).map(s=>s.id)])];if(i==cur)select(i)}catch(e){alert('Detection failed: '+e.message)}}
async function detectAll(){for(let i=0;i<items.length;i++)if(items[i].scale)await detect1(i)}
function advice(it){const d=it.det;let h=`<div class="card adv"><h3>Detection – ${d.engines.join(' + ')}</h3>${d.warning?'<p class="conf">'+esc(d.warning)+'</p>':''}`;
 h+=d.suggestions.map(s=>`<p>${s.id} <b>${F(s.id)?.name}</b> – ${Math.round(s.score*100)}% <span class="conf">${esc(s.why)}</span></p>`).join('')||'<p>No failures detected. Tick types manually if you see one.</p>';
 h+='</div>';return h+it.f.types.map((id,i)=>{const f=F(id);return f?`<div class="card adv"><h4>${String.fromCharCode(65+i)} · ${f.name} <span class="conf">[${f.cat}]</span></h4><p>${f.what}</p><b>Probable causes</b><ul>${f.causes.map(x=>`<li>${x}</li>`).join('')}</ul><b>Solutions</b><ul>${f.fix.map(x=>`<li>${x}</li>`).join('')}</ul><b>Recommendations</b><ul>${f.rec.map(x=>`<li>${x}</li>`).join('')}</ul></div>`:''}).join('')}
function getGPS(){navigator.geolocation?.getCurrentPosition(p=>{const gp={lat:p.coords.latitude,lon:p.coords.longitude};items.forEach(i=>i.gps=i.gps||gp);$('gps').textContent=gp.lat.toFixed(5)+', '+gp.lon.toFixed(5)},()=>$('gps').textContent='GPS unavailable')}
function voice(){const R=window.SpeechRecognition||window.webkitSpeechRecognition;if(!R)return alert('Voice not supported in this browser');const r=new R();r.onresult=e=>$('notes').value+=' '+e.results[0][0].transcript;r.start()}
function payload(it){const f=it.f;return{element:f.el,element_type:f.et,growing:!!f.grow,weather:f.wx,load:f.ld,assigned_to:f.asg,deadline:f.dead,notes:f.notes,types:f.types,width_mm:it.M.wd,length_mm:it.M.ln,mm_per_px:it.scale,
 lat:it.gps?.lat,lon:it.gps?.lon,inspector:S.insp,reg_no:S.reg,signature:sg.toDataURL()}}
async function send(fields,url){const fd=new FormData();fd.append('image',await fetch(url).then(r=>r.blob()),'p.jpg');fd.append('fields',JSON.stringify(fields));return J('/api/findings',{method:'POST',body:fd})}
const getQ=()=>JSON.parse(localStorage.getItem('ss_queue')||'[]');
async function saveOne(i){const it=items[i];if(it.saved)return;const fields=payload(it);try{const r=await send(fields,it.url);it.saved=r.no;it.f.types=r.types;it.res=r}catch(e){if(e instanceof TypeError){try{localStorage.setItem('ss_queue',JSON.stringify([...getQ(),{fields,url:it.url}]));it.saved='QUEUED'}catch(x){alert('Offline storage full')}}else throw e}}
async function saveCurrent(){sync();try{await saveOne(cur);select(cur);if(items[cur].res)$('advice').innerHTML=`<div class="card adv"><h3>${items[cur].res.no} <span class="badge ${items[cur].res.risk}">${items[cur].res.risk}</span></h3><p>${esc(items[cur].res.action)}</p></div>`+advice(items[cur].det||{engines:[],suggestions:[]})}catch(e){alert(e.message)}}
async function saveAll(){sync();for(let i=0;i<items.length;i++)try{await saveOne(i)}catch(e){alert(items[i].f.el+': '+e.message)}strip();alert('Done')}
async function flushQ(){const q=getQ();if(!q.length)return;const rest=[];for(const x of q){try{await send(x.fields,x.url)}catch(e){rest.push(x)}}localStorage.setItem('ss_queue',JSON.stringify(rest))}
function net(){$('net').textContent=navigator.onLine?'● online':'○ offline (queueing)';if(navigator.onLine)flushQ()}addEventListener('online',net);addEventListener('offline',net);
// ---------- register
async function renderReg(){const p=new URLSearchParams();if($('fs').value)p.set('status',$('fs').value);if($('fr').value)p.set('risk',$('fr').value);const r=await J('/api/findings?'+p);
 $('regT').innerHTML='<tr><th>No.</th><th>Photo</th><th>Element</th><th>Failures</th><th>Width</th><th>Risk</th><th>Action</th><th>Assigned</th><th>Due</th><th>Status</th><th></th></tr>'+r.map(x=>`<tr><td>${x.no}</td><td><img src="${tq('/api/photos/'+x.photo)}" height="40"></td><td>${esc(x.element)}</td><td>${x.types.map(t=>F(t)?.name).join('; ')}</td><td>${x.width_mm??'—'}</td><td><span class="badge ${x.risk}">${x.risk}</span></td><td>${esc(x.action)}</td>
 <td><input value="${esc(x.assigned_to||'')}" onchange="patch(${x.id},{assigned_to:this.value})"></td><td><input type="date" value="${x.deadline||''}" onchange="patch(${x.id},{deadline:this.value})"></td>
 <td><select onchange="patch(${x.id},{status:this.value})">${['Open','In Progress','Closed'].map(s=>`<option ${s==x.status?'selected':''}>${s}</option>`).join('')}</select></td><td><button class="s" onclick="afterPhoto(${x.id})">After photo</button><button class="s" onclick="del(${x.id})">🗑</button></td></tr>`).join('')}
async function patch(id,b){await J('/api/findings/'+id,{method:'PATCH',headers:{'Content-Type':'application/json'},body:JSON.stringify(b)});renderReg()}
async function del(id){if(confirm('Delete finding?')){await J('/api/findings/'+id,{method:'DELETE'});renderReg()}}
function afterPhoto(id){const i=document.createElement('input');i.type='file';i.accept='image/*';i.onchange=async()=>{const fd=new FormData();fd.append('image',i.files[0]);await J(`/api/findings/${id}/after`,{method:'POST',body:fd});renderReg()};i.click()}
async function fillEls(){const e=await J('/api/elements');$('trEl').innerHTML=e.map(x=>`<option>${esc(x.code)}</option>`).join('');trend()}
function trend(){if($('trEl').value)$('trImg').src=tq('/api/elements/'+encodeURIComponent($('trEl').value)+'/trend.png')+'&t='+Date.now()}
// ---------- report / guide / checklist
$('rd').value=new Date().toISOString().slice(0,10);
function dailyPdf(){dlf('/api/reports/daily.pdf?'+new URLSearchParams({date:$('rd').value,project:S.proj,inspector:S.insp,reg:S.reg}))}
function renderLib(){const q=($('q').value||'').toLowerCase();$('libOut').innerHTML=FAIL.filter(f=>(f.name+f.what+f.cat).toLowerCase().includes(q)).map(f=>`<div class="card adv"><h4>${f.id} · ${f.name} <span class="badge ${f.sev}">${f.sev}</span></h4><p>${f.what}</p><b>Causes</b><ul>${f.causes.map(x=>`<li>${x}</li>`).join('')}</ul><b>Solutions</b><ul>${f.fix.map(x=>`<li>${x}</li>`).join('')}</ul><b>Recommendations</b><ul>${f.rec.map(x=>`<li>${x}</li>`).join('')}</ul></div>`).join('')}
async function renderChk(){if(!$('cl').options.length)$('cl').innerHTML=Object.keys(CHK).map(k=>`<option>${k}</option>`).join('');const k=$('cl').value,r=await J('/api/checklists/'+encodeURIComponent(k));
 $('chkOut').innerHTML=r.items.map((t,i)=>`<label style="font-size:14px;color:#222"><input type="checkbox" ${r.ticks[i]?'checked':''}> ${t}</label>`).join('');$('chkSign').value=r.signed_by||''}
async function saveChk(){await post('/api/checklists/'+encodeURIComponent($('cl').value),{ticks:[...document.querySelectorAll('#chkOut input')].map(c=>c.checked),signed_by:$('chkSign').value,project:S.proj});alert('Saved')}
async function chkPdf(){await saveChk();dlf('/api/checklists/'+encodeURIComponent($('cl').value)+'/pdf')}
(async()=>{try{const r=await J('/api/failures');FAIL=r.failures;CHK=r.checklists;localStorage.setItem('ss_lib',JSON.stringify(r))}catch(e){const r=JSON.parse(localStorage.getItem('ss_lib')||'{"failures":[],"checklists":{}}');FAIL=r.failures;CHK=r.checklists}
 if('serviceWorker'in navigator)navigator.serviceWorker.register('/sw.js').catch(()=>{});net();go(location.hash.startsWith('#element=')?'elem':'dash');if(location.hash.startsWith('#element='))showEl(decodeURIComponent(location.hash.slice(9)))})();
