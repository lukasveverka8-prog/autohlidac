// Záložky Auta / Díly, skrytí inzerátů bez fotky, město a kraj
(()=>{
const vse=new Map(), bezFotky=new Set(), puvodni=render;
let zalozka='auto', cekam;
const lista=document.createElement('div');
lista.className='bar';
lista.innerHTML='<button class="seg" data-zal="auto">Auta</button><button class="seg" data-zal="dily">Díly a kola</button>';
document.querySelector('main').prepend(lista);
render=function(){
 CARS.forEach(c=>vse.set(c.url,c));
 CARS.length=0;
 vse.forEach(c=>{if(FOTKY[c.id]&&!bezFotky.has(c.url)&&(c.kat||'auto')===zalozka)CARS.push(c)});
 puvodni();
 document.querySelectorAll('#grid .card').forEach(k=>{
  const c=vse.get(k.querySelector('.cover').getAttribute('href'));
  if(!c)return;
  k.querySelector('.foot span').textContent=c.city?(c.region==='Praha'?c.city:`${c.city} (${c.region} kraj)`):(!c.region||c.region==='Neuvedeno'?'ČR':c.region+' kraj');
 });
 lista.querySelectorAll('button').forEach(b=>b.setAttribute('aria-pressed',b.dataset.zal===zalozka));
};
lista.onclick=e=>{const z=e.target.dataset.zal;if(!z)return;zalozka=z;render();build();render()};
// fotka se nenačetla → inzerát schovat
document.addEventListener('error',e=>{
 const k=e.target.tagName==='IMG'&&e.target.closest('.card');
 if(!k)return;
 bezFotky.add(k.querySelector('.cover').getAttribute('href'));
 clearTimeout(cekam);cekam=setTimeout(render,200);
},true);
render();build();render();
})();
