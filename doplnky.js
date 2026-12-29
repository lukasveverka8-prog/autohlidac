// AutoTip.cz: vzhled, světlý/tmavý režim, typ inzerátu, filtry
(()=>{
const css=document.createElement('style');
css.textContent=`
:root{--bg:#0f141b;--panel:#171e27;--line:#29333f;--gold:#ffa51f}
:root[data-theme=light]{color-scheme:light;--bg:#f4f6f9;--panel:#fff;--line:#dfe4eb;--txt:#17202b;--mut:#5f6c7e;--gold:#f59a0b}
:root[data-theme=light] .chips button[aria-pressed=true],:root[data-theme=light] .seg[aria-pressed=true],:root[data-theme=light] .price{color:#a85d00}
.badge{color:#fff}.price{font-size:21px}
h1{display:flex;align-items:center;gap:8px}h1 svg{width:24px;height:24px;stroke:var(--gold);fill:none;stroke-width:2.5}
.chips button i{display:inline-grid;place-items:center;width:17px;height:17px;margin-right:5px;border-radius:50%;border:1px solid var(--mut);font:700 10px Archivo,sans-serif;font-style:normal}
.odo{display:flex;gap:8px;margin:4px 0}.odo input{width:50%;min-width:0;background:var(--bg);border:1px solid var(--line);border-radius:8px;padding:6px 8px}
#typ{display:flex;gap:4px;margin-bottom:18px}#typ button{flex:1;padding:6px 4px;font-size:13px}
#stitky{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 12px}#stitky button{padding:3px 10px;font-size:13px}
.chips img{width:26px;height:26px;padding:2px;margin-right:6px;vertical-align:middle;background:#fff;border-radius:6px}
.foot a.misto{position:relative;z-index:2;color:inherit}`;
document.head.append(css);

const vse=new Map(), bezFotky=new Set(), puvRender=render, puvBuild=build;
let typ='auto', cekam, vsechny=false;
const VOLNE=['km','price','kw'];   // bez přednastavených mezí
VOLNE.forEach(k=>{RANGES[k][1]=0;RANGES[k][2]=Infinity;rng[k]=[0,Infinity]});
const text=(k,[a,b])=>[a>0?'od '+fmt[k](a):'',b<Infinity?'do '+fmt[k](b):''].join(' ').trim();
const el=(tag,id,html)=>Object.assign(document.createElement(tag),{id,innerHTML:html||''});

document.title='AutoTip.cz – ojetá auta a díly';
$('h1').innerHTML='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 18a9 9 0 1 1 16 0M12 14l4-5"/></svg>AutoTip.cz';

const obnovit=el('button','obnovit','🔄 Obnovit');
obnovit.onclick=()=>location.reload();
$('#favs').before(obnovit);

const rezim=el('button','rezim');
const nastav=t=>{document.documentElement.dataset.theme=t;rezim.textContent=t==='light'?'🌙 Tmavý':'☀️ Světlý';try{localStorage.setItem('rezim',t)}catch(e){}};
$('#favs').before(rezim);
let ulozeny;try{ulozeny=localStorage.getItem('rezim')}catch(e){}
nastav(ulozeny||(matchMedia('(prefers-color-scheme: light)').matches?'light':'dark'));
rezim.onclick=()=>nastav(document.documentElement.dataset.theme==='light'?'dark':'light');

const prepinac=el('div','typ','<button class="seg" data-zal="auto">Auta</button><button class="seg" data-zal="dily">Díly, kola a ostatní</button>');
$('#filters').before(prepinac);
const stitky=el('div','stitky');$('#grid').before(stitky);

build=function(){
 puvBuild();
 const pocet={};vse.forEach(c=>pocet[c.brand]=(pocet[c.brand]||0)+1);
 const znacky=$$('[data-g=brand]').sort((a,b)=>(pocet[b.dataset.v]||0)-(pocet[a.dataset.v]||0));
 znacky.forEach((b,n)=>{
  const i=document.createElement('i');i.textContent=b.dataset.v[0];i.setAttribute('aria-hidden','true');
  const logo=new Image();logo.alt='';
  const jm=b.dataset.v.split('-')[0].normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase();
  logo.onload=()=>i.replaceWith(logo);
  logo.src=`https://cdn.jsdelivr.net/npm/simple-icons@13.21.0/icons/${jm}.svg`;
  b.prepend(i);b.parentNode.append(b);
  b.hidden=!vsechny&&n>=9&&!sel.brand.has(b.dataset.v);
 });
 if(znacky.length>9){
  const dalsi=el('button','dalsi','');dalsi.textContent=vsechny?'Méně značek':`+ Další (${znacky.length-9})`;
  dalsi.onclick=()=>{vsechny=!vsechny;znacky.forEach((b,n)=>b.hidden=!vsechny&&n>=9&&!sel.brand.has(b.dataset.v));dalsi.textContent=vsechny?'Méně značek':`+ Další (${znacky.length-9})`};
  znacky[0].parentNode.append(dalsi);
 }
 Object.keys(RANGES).forEach(k=>{
  const d=document.createElement('div');d.className='odo';
  d.innerHTML=[0,1].map(i=>`<input type="number" data-n="${k}" data-i="${i}" placeholder="${i?'do':'od'}" min="0" step="${{km:5000,price:10000,kw:10}[k]||1}" aria-label="${RANGES[k][0]} ${i?'do':'od'}">`).join('');
  $('#o-'+k).after(d);
  if(VOLNE.includes(k)){$('#o-'+k).hidden=true;$$(`[data-r="${k}"]`).forEach(x=>x.remove())}
 });
};

render=function(){
 CARS.forEach(c=>vse.set(c.url,c));
 CARS.length=0;
 vse.forEach(c=>{const k=c.kat||'auto';if(FOTKY[c.id]&&!bezFotky.has(c.url)&&(typ==='auto')===(k==='auto'))CARS.push(c)});
 puvRender();
 $$('#grid .card').forEach(k=>{
  const c=vse.get(k.querySelector('.cover').getAttribute('href'));if(!c)return;
  const s=k.querySelector('.foot span');
  if(!c.city){s.textContent='📍 '+(!c.region||c.region==='Neuvedeno'?'ČR':c.region+' kraj');return}
  const a=document.createElement('a');a.className='misto';a.target='_blank';a.rel='noopener';
  a.textContent=`📍 ${c.city}${c.psc?' '+c.psc:''}${c.region==='Praha'?'':', '+c.region+' kraj'}`;
  a.href='https://www.google.com/maps/search/?api=1&query='+encodeURIComponent(c.gps||`${c.psc||''} ${c.city}, Česko`);
  s.replaceChildren(a);
 });
 $$('[data-n]').forEach(i=>{const v=rng[i.dataset.n][+i.dataset.i];if(i!==document.activeElement)i.value=v===Infinity||(v===0&&VOLNE.includes(i.dataset.n))?'':v});
 $$('[data-r]').forEach(i=>i.value=rng[i.dataset.r][+i.dataset.i]);
 $$('#typ button').forEach(b=>b.setAttribute('aria-pressed',b.dataset.zal===typ));
 const s=[];
 if($('#q').value.trim())s.push(['q','',$('#q').value.trim()]);
 for(const k in sel)sel[k].forEach(v=>s.push(['g',k,v]));
 for(const k in rng){const r=RANGES[k];if(rng[k][0]!==r[1]||rng[k][1]!==r[2])s.push(['r',k,`${r[0]}: ${VOLNE.includes(k)?text(k,rng[k]):rtext(k)}`])}
 stitky.replaceChildren(...s.map(([t,k,v])=>{
  const b=el('button','',''),text=v;b.textContent=text+' ✕';
  b.onclick=()=>{
   if(t==='q')$('#q').value='';
   else if(t==='g'){sel[k].delete(v);$$(`[data-g="${k}"]`).forEach(x=>x.setAttribute('aria-pressed',sel[k].has(x.dataset.v)))}
   else rng[k]=[RANGES[k][1],RANGES[k][2]];
   render();
  };
  return b;
 }));
};

prepinac.onclick=e=>{const z=e.target.dataset.zal;if(!z)return;typ=z;render();build();render()};
document.addEventListener('change',e=>{
 const k=e.target.dataset.n;if(!k)return;
 const i=+e.target.dataset.i,[,min,max]=RANGES[k];
 let v=e.target.value===''?(i?max:min):Math.min(max,Math.max(min,+e.target.value||0));
 rng[k][i]=i?Math.max(v,rng[k][0]):Math.min(v,rng[k][1]);
 e.target.value=rng[k][i]===Infinity||(VOLNE.includes(k)&&!rng[k][i])?'':rng[k][i];render();
});
document.addEventListener('error',e=>{
 const k=e.target.tagName==='IMG'&&e.target.closest('.card');if(!k)return;
 bezFotky.add(k.querySelector('.cover').getAttribute('href'));
 clearTimeout(cekam);cekam=setTimeout(render,200);
},true);
render();build();render();
})();
