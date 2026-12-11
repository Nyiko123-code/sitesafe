(()=>{
const idb=()=>new Promise((res,rej)=>{const r=indexedDB.open('ss_audio',1);r.onupgradeneeded=()=>r.result.createObjectStore('c');r.onsuccess=()=>res(r.result);r.onerror=()=>rej(r.error)});
const tx=async(m,fn)=>{const d=await idb();return new Promise((res,rej)=>{const t=d.transaction('c',m),r=fn(t.objectStore('c'));t.oncomplete=()=>res(r.result);t.onerror=()=>rej(t.error)})};
const put=(k,v)=>tx('readwrite',s=>s.put(v,k)),get=k=>tx('readonly',s=>s.get(k)),del=k=>tx('readwrite',s=>s.delete(k));
const RK='ss_audio_retry',rq=()=>JSON.parse(localStorage.getItem(RK)||'[]'),rqAdd=(fid,key)=>localStorage.setItem(RK,JSON.stringify([...rq(),{fid,key}]));
const mime=()=>['audio/webm;codecs=opus','audio/webm','audio/mp4','audio/ogg'].find(t=>window.MediaRecorder&&MediaRecorder.isTypeSupported(t))||'';
const btn=()=>document.querySelector('button[onclick="voice()"]');
function box(){let b=document.getElementById('audBox');if(!b){b=document.createElement('div');b.id='audBox';btn().after(b)}return b}
async function showAud(){const b=box();b.innerHTML='';if(cur<0||!items[cur]||!items[cur].aud)return;const blob=await get(items[cur].aud);if(!blob)return;
 const a=document.createElement('audio');a.controls=true;a.style.width='100%';a.src=URL.createObjectURL(blob);
 const r=document.createElement('button');r.className='s';r.textContent='🗑 Remove recording';r.onclick=async()=>{await del(items[cur].aud);items[cur].aud=null;showAud()};b.append(a,r)}
let rec=null,stream=null,timer=null,chunks=[];
window.voice=async function(){
 if(rec&&rec.state==='recording'){rec.stop();return}
 if(cur<0)return alert('Add a photo first, then record a note for it');
 if(!navigator.mediaDevices||!window.MediaRecorder)return alert('Audio recording is not supported in this browser');
 try{stream=await navigator.mediaDevices.getUserMedia({audio:true})}catch(e){return alert('Microphone permission was denied')}
 const m=mime(),idx=cur,t0=Date.now();chunks=[];rec=new MediaRecorder(stream,m?{mimeType:m}:{});
 rec.ondataavailable=e=>{if(e.data.size)chunks.push(e.data)};
 rec.onstop=async()=>{clearInterval(timer);stream.getTracks().forEach(t=>t.stop());btn().textContent='🎤 Record voice note';
  const blob=new Blob(chunks,{type:rec.mimeType||m||'audio/webm'});
  if(blob.size){const k='a_'+Date.now();await put(k,blob);if(items[idx].aud)await del(items[idx].aud);items[idx].aud=k}
  if(cur===idx)showAud()};
 rec.start();btn().textContent='⏹ Stop (0:00)';
 timer=setInterval(()=>{const s=Math.floor((Date.now()-t0)/1000);btn().textContent='⏹ Stop ('+Math.floor(s/60)+':'+String(s%60).padStart(2,'0')+')';if(s>=300)rec.stop()},500)};
const _select=select;window.select=function(i){_select(i);showAud()};
const _payload=payload;window.payload=function(it){const f=_payload(it);if(it.aud)f.aud=it.aud;return f};
async function up(fid,key){const blob=await get(key);if(!blob)return;const fd=new FormData();fd.append('audio',blob,'note');await J('/api/findings/'+fid+'/audio',{method:'POST',body:fd});await del(key)}
const _send=send;window.send=async function(fields,url){const res=await _send(fields,url);if(fields.aud){try{await up(res.id,fields.aud)}catch(e){rqAdd(res.id,fields.aud)}}return res};
async function flushA(){const l=rq(),rest=[];for(const x of l){try{await up(x.fid,x.key)}catch(e){rest.push(x)}}localStorage.setItem(RK,JSON.stringify(rest))}
addEventListener('online',flushA);flushA();
const _rr=renderReg;window.renderReg=async function(){await _rr();
 try{const m={};(await J('/api/findings')).forEach(f=>{if(f.audio)m[f.no]=f.audio});
  document.querySelectorAll('#regT tr').forEach(tr=>{const c=tr.cells[0];if(!c||c.tagName!=='TD')return;const a=m[c.textContent.trim()];
   if(a){const el=document.createElement('audio');el.controls=true;el.preload='none';el.style.width='150px';el.src=tq('/api/photos/'+a);tr.cells[tr.cells.length-1].append(el)}})}catch(e){}};
})();
