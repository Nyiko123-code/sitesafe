(()=>{
document.body.classList.add('home');
const hb=document.createElement('button');hb.id='homeBtn';hb.textContent='\u2302 Home';hb.onclick=()=>go('dash');
const hd=document.querySelector('header');hd.insertBefore(hb,document.getElementById('nav'));
const _go=go;window.go=function(id){document.body.classList.toggle('home',id==='dash');scrollTo(0,0);return _go(id)};
window.startInspection=function(){go('scan');document.getElementById('cam').click()};
})();
