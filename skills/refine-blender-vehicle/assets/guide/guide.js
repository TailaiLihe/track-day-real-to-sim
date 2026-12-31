/* Copyright (c) 2026 Tailai Lihe · MIT */
'use strict';
(()=>{
const $=q=>document.querySelector(q), all=(q,root=document)=>Array.from(root.querySelectorAll(q))
const byId=id=>document.getElementById(id)
const bank=JSON.parse($('#media').textContent)
const src=path=>bank[path]||path
const plain=(id,txt)=>byId(id).textContent=txt
const push=(id,file,alt,kind='case')=>{
 const img=byId(id);img.src=src('assets/'+kind+'/'+file);img.alt=alt
}
all('img[data-src]').forEach(img=>{img.src=src(img.dataset.src)})
const active=(elt,on)=>elt.setAttribute('aria-pressed',String(on))
const select=(nav,n)=>all('button',nav).forEach((b,i)=>active(b,i===n))
function tabs(id,labels,fn,pick=0){
 const nav=byId(id)
 nav.replaceChildren()
 labels.forEach((label,i)=>{
   const b=document.createElement('button');b.type='button';b.textContent=label
   b.onclick=()=>{select(nav,i);fn(i)}
   nav.append(b)
 })
 select(nav,pick)
 fn(pick)
}
for (const wipe of all('.wipe')){
 const range=wipe.querySelector('input')
 const update=()=>{
   const v=Number(range.value)
   wipe.style.setProperty('--cut',v+'%')
   range.setAttribute('aria-valuetext',wipe.dataset.a+' '+v+'% / '+wipe.dataset.b+' '+(100-v)+'%')
   wipe.querySelector('.tag.left').hidden=v*wipe.clientWidth/100<95
   wipe.querySelector('.tag.right').hidden=(100-v)*wipe.clientWidth/100<95
 }
 const move=e=>{
   const rect=range.getBoundingClientRect()
   range.value=String(Math.min(100,Math.max(0,Math.round(100*(e.clientX-rect.left)/rect.width))))
   update()
 }
 range.addEventListener('input',update)
 range.addEventListener('pointerdown',e=>{
   if(!e.isPrimary||e.button!==0)return
   e.preventDefault();range.focus({preventScroll:true});range.setPointerCapture(e.pointerId);move(e)
 })
 range.addEventListener('pointermove',e=>{if(e.isPrimary&&range.hasPointerCapture(e.pointerId))move(e)})
 range.addEventListener('pointerup',e=>{if(range.hasPointerCapture(e.pointerId)){move(e);range.releasePointerCapture(e.pointerId)}})
 range.ondblclick=()=>{range.value='50';update()}
 window.addEventListener('resize',update)
 update()
}
all('[data-hood]').forEach(b=>b.onclick=()=>{
 const isPlain=b.dataset.hood==='plain'
 const v=isPlain?['hood-crease.jpg','hood-survey.jpg']:['hood-before.jpg','hood-after.jpg']
 const desc=isPlain?'Plain gloss':'Carbon weave'
 push('hood-left',v[0],desc+', earlier reflection pinched below the vents')
 push('hood-right',v[1],desc+', continuous reflection on the restored surface')
 all('[data-hood]').forEach(btn=>active(btn,b===btn))
})
const presets={a1:[212,640,'',''],a2:[1440,640,480,80]}
const calcFields=all('.fields input')
let calcSource='example'
function showScale(){
 plain('calc-kind',calcSource==='local'?'Current photo':calcSource==='demo'?'No. 159 profile':calcSource==='manual'?'Manual input':'Sample wing')
 const [sp,tg,r,l]=calcFields.map(i=>Number(i.value))
 const ok=n=>Number.isFinite(n)&&n>0
 const fmt=n=>!ok(n)?'—':n>99999||n<.01?n.toExponential(2):Number(n.toFixed(2)).toString()
 const rc=ok(sp)&&ok(tg)&&ok(sp/tg),sc=ok(r)&&ok(l)&&ok(r/l)
 plain('ratio',rc?fmt(sp/tg)+'×':'—');plain('density',sc?fmt(r/l):'—')
 plain('span',sc&&ok(sp)?fmt(sp/(r/l)):'—')
 const hint=!rc?'Both spans must be positive.':sp<tg?'This feature will be enlarged. Look for a closer original.':'Enough pixels. Check focus and occlusion.'
 plain('scalehint',hint+(sc?'Use only a nearby ruler in the same plane and direction.':'No valid ruler. Comparing pixel spans only.'))
 all('[data-example]').forEach(b=>active(b,presets[b.dataset.example].every((v,i)=>String(v)===calcFields[i].value)))
}
calcFields.forEach((i,n)=>i.oninput=()=>{
 if(calcSource==='example'){
  if(n===0||n===2)calcFields.forEach((j,k)=>{if(n!==k)j.value=''})
  calcSource='manual'
 }
 showScale()
})
all('[data-example]').forEach(b=>b.onclick=()=>{
 calcSource='example';calcFields.forEach((input,i)=>input.value=presets[b.dataset.example][i]);showScale()
})
showScale()

// Display the selected image directly. All points are in the oriented source image.
const measure=$('#measure-img'),paper=$('#trace-paper'),win=$('.trace-window')
const choose=$('#local-photo'),zoomBtns=all('#trace-zoom button'),marks=[$('#point-a'),$('#point-b')]
const example='assets/case/ride-after.webp',sample=[[367,453],[1067,453]]
let pts=sample.slice(),distance=0,photoUrl='',generation=0
marks.forEach((el,i)=>el.dataset.key='AB'[i])
function readout(){
 const w=measure.naturalWidth,h=measure.naturalHeight
 if(!(w&&h))return
 const rw=paper.clientWidth/w,rh=paper.clientHeight/h
 marks.forEach((el,i)=>{
  el.hidden=!pts[i]
  if(pts[i]){el.style.left=pts[i][0]*rw+'px';el.style.top=pts[i][1]*rh+'px'}
 })
 const seg=$('#segment');seg.hidden=pts.length!==2
 distance=0
 if(!seg.hidden){
  const [[ax,ay],[bx,by]]=pts
  const dx=bx-ax,dy=by-ay
  distance=Math.hypot(dx,dy)
  Object.assign(seg.style,{left:ax*rw+'px',top:ay*rh+'px',width:Math.hypot(dx*rw,dy*rh)+'px',
    transform:'rotate('+Math.atan2(dy*rh,dx*rw)+'rad)'})
 }
 plain('measured',distance?distance.toFixed(1):'—')
 $('#measure-undo').disabled=!pts.length
 $('#use-span').disabled=$('#use-scale').disabled=!distance
 const xy=pts.map((v,i)=>'AB'[i]+' ('+v.map(x=>x.toFixed(1)).join(', ')+')').join(' ')
 plain('photo-note',w+' × '+h+' px '+(xy?xy+'. ':'')+
   (pts.length<2?'Select '+(pts.length?'endpoint B.':'starting point A.'):distance?'Click again to start a new measurement.':'Points coincide. Pick again.'))
}
function magnify(level,keep=true){
 const center=keep&&paper.clientWidth?[(win.scrollLeft+win.clientWidth/2)/paper.clientWidth,
  (win.scrollTop+win.clientHeight/2)/paper.clientHeight]:[.5,.5]
 zoomBtns.forEach((b,i)=>active(b,i===level))
 paper.style.width=level?measure.naturalWidth*level+'px':'100%'
 win.scrollLeft=level?center[0]*paper.clientWidth-win.clientWidth/2:0
 win.scrollTop=level?center[1]*paper.clientHeight-win.clientHeight/2:0
 readout()
}
measure.addEventListener('load',()=>magnify(0,false))
$('#tracer').addEventListener('toggle',()=>{if($('#tracer').open)readout()})
zoomBtns.forEach((b,i)=>b.onclick=()=>magnify(i))
if(window.ResizeObserver)new ResizeObserver(readout).observe(paper)
else window.addEventListener('resize',readout)
paper.onclick=e=>{
 const rect=measure.getBoundingClientRect()
 if(!rect.width||!rect.height||!measure.naturalWidth)return
 if(pts.length===2)pts=[]
 pts.push([(e.clientX-rect.left)/rect.width*measure.naturalWidth,(e.clientY-rect.top)/rect.height*measure.naturalHeight])
 readout()
}
$('#measure-again').onclick=()=>{pts=[];readout()}
$('#measure-undo').onclick=()=>{pts.pop();readout()}
function clearValues(){
 calcFields.forEach(i=>i.value='');calcSource='manual';showScale()
}
function fillSpan(n){
 if(!distance)return
 const current=photoUrl?'local':'demo'
 if(calcSource==='example'||(calcSource!=='manual'&&calcSource!==current))clearValues()
 calcSource=current
 calcFields[n].value=distance.toFixed(2)
 if(n===2)calcFields[3].value=''
 showScale()
 const next=n===2?3:!calcFields[1].value?1:0
 $('#scale').scrollIntoView({block:'center'})
 calcFields[next].focus({preventScroll:true})
}
$('#use-span').onclick=()=>fillSpan(0)
$('#use-scale').onclick=()=>fillSpan(2)
function setImage(url){
 const old=photoUrl
 photoUrl=url;pts=url?[]:sample.slice()
 measure.alt=url?'Current local photo':'No. 159 profile with about 700 px between hubs'
 measure.src=url||src(example)
 plain('photo-id',url?'Local photo · this page only':'No. 159 · J2 profile © Tailai Lihe')
 if(old)URL.revokeObjectURL(old)
 clearValues()
 if(measure.complete)magnify(0,false)
}
$('#trace-demo').onclick=()=>{generation++;setImage('')}
$('#choose-photo').onclick=()=>choose.click()
choose.onchange=async()=>{
 const pic=choose.files[0];choose.value='';if(!pic)return
 const ticket=++generation
 const supported=['image/jpeg','image/png','image/webp','image/heic','image/heif'].includes(pic.type)
 if(!(supported||(!pic.type&&/\.(?:heic|heif|jpe?g|png|webp)$/i.test(pic.name)))||pic.size>35000000){
  plain('photo-note','Choose a JPG, PNG or WebP up to 35 MB. Current image unchanged.');return
 }
 const url=URL.createObjectURL(pic),checkPic=new Image()
 checkPic.src=url
 try{
  await checkPic.decode()
  if(ticket!==generation){URL.revokeObjectURL(url);return}
  if(!checkPic.naturalWidth||!checkPic.naturalHeight)throw Error()
  setImage(url)
 }catch{
  URL.revokeObjectURL(url)
  if(ticket===generation)plain('photo-note','Decode failed. Try a same-size JPG, PNG or WebP. Current image unchanged.')
 }
}
readout()
const items=[
 ['Fender','Recess the panel behind the tire','16 / Behind the front wheel',2,[
 ['Old clay','arch-before.jpg','The old arch still bulges behind the wheel. Black paint alone leaves the profile uncut.'],
 ['New clay','arch-clay.jpg','Recess the trailing edge and keep a nearly horizontal triangular shelf. The opening reads even with weave and gold switched off.'],
 ['Finished','arch-weave.jpg','Two stripes appear in profile. A high oblique shows one film around the shelf edge.']
 ],'Compare old clay, new clay and finish in order. Verify the section and check that the film sits flush.'],
 ['Brakes','The disc hat accounts for most of the depth','E2 / F958',1,[
 ['Clay','brake-clay.png','The early clay checks assembly order. Brake details were still in development.'],
 ['No spacer','brake-off.webp','The spacer came off with the rim. Look at the silver hat, concentric rotor wear and dirt in the arch.'],
 ['Spacer on','brake-on.webp','A 10 mm spacer is back. Look for the thin dark piece at the center of the larger protrusion.']
 ],'Turn the wheel 90°. The disc and rim spin together while the caliper follows the knuckle.'],
 ['Tower','The hidden center hole','V7 / Engine bay',0,[
 ['Assembled','tower-dressed.jpg','Trim covers the center hole. Part of the white tower remains visible at lower left. The airbox is recessed under the brace.'],
 ['Trim off','tower-open.jpg','With the cover removed the hole and ribs are visible. Compare the lower left and upper right mounting points for symmetry.']
 ],'Use detached views for internal structure and assembled views for occlusion. Place tower and brace before shaping the airbox relief.'],
 ['Floor','What belongs between the exhausts?','B10 / Center heat shield',1,[
 ['U01','floor-before.jpg','Dark cabin floor shows between the pipes. Looking only at side panels can miss this.'],
 ['U02','floor-after.jpg','Add the ribbed shield and neighboring panels. Of 309 upward rays, early floor hits fall from 273 to 0.']
 ],'Inspect edges and screw heads from the same camera for any trace of exposed cabin floor.'],
 ['Steering','Wheel off, factory controls in place','V10.2 / Driver',0,[
 ['Fitted','steering-on.jpg','Rebuild the rim to the confirmed 300 mm diameter. Inspect spokes, quick release and driver sight lines to the instruments.'],
 ['Removed','steering-off.jpg','Rim and spokes leave the column. Both original button groups, paddles, red button and base stay in position.']
 ],'All 173 column parts retained their world transforms across the two states. The six-hole pitch circle is estimated.'],
 ['Seats and trunk','A bent belt keeps its unfolded width','V10.2 / Cabin and trunk',0,[
 ['EVO seats','seat.jpg','The silver six-point belts look narrow where they fold below the shoulder slots. Measured along each cross section they stay two inches wide.'],
 ['Bare trunk','cargo.jpg','Check stamped steps, battery position and brackets from the rear. Register the blue brace with the front seats.']
 ],'These are different angles. Across 28 belt segments and 2610 sections, unfolded width was about 50.80 mm. Stacked tails are a static approximation.']
]
let part=0
tabs('parts-nav',items.map(i=>i[0]),i=>{
 part=i
 const [name,title,id,defaultView,options,tip]=items[i]
 plain('part-title',title);plain('part-index','159 / '+name);plain('part-tip',tip)
 tabs('part-tabs',options.map(t=>t[0]),j=>{
    const [label,file,caption]=options[j]
    push('part-img',file,name+' · '+label+' · '+caption)
    plain('part-id',id+' · '+label);plain('part-note',caption)
 },defaultView)
})
$('#next-part').onclick=()=>all('#parts-nav button')[(part+1)%items.length].click()
const paint=[
 ['Miswired','wrong','Exaggerated coat distortion','At 1300 µm and strength 0.62 the coarse bump blurs the second strip. This deliberate error makes the effect obvious.'],
 ['Clean','smooth','Begin with a clean coat normal','Base flakes remain active. Find a sharp reflection boundary before judging how the paint affects its width.'],
 ['Separate','separate','Use independent normals','Send flakes to each base Normal. Chain three gentle bumps from low to fine into Coat Normal. Expect a subtle difference from the clean sample.'],
 ['Card moved','moved','The reflection rises 23 pixels','Moving only the thin card from Y 0.360 m to 0.518 m shifts the local peak in column 300 from row 223 to row 200. Paint settings stay fixed.']
]
tabs('paint-tabs',paint.map(p=>p[0]),i=>{
 const [label,file,title,note]=paint[i]
 push('paint-img',file+'.png',label+' · '+title,'lab');plain('paint-title',title);plain('paint-note',note)
 $('#paint-sight').hidden=i!==3
},2)
$('#marks').onclick=e=>{
 const b=e.currentTarget,show=b.getAttribute('aria-pressed')!=='true'
 active(b,show);all('#roads .sight').forEach(n=>n.hidden=!show)
 b.textContent=show?'Hide samples':'Show samples'
}
const suns=[['A · Front','front'],['B · Side','side'],['C · Side, wear off','clean']]
const readings=[
 ['Badge stripe',827,394,883,405,221.4,152.6,152.6,'Side light lowers the stripe by about 69. Removing wear has almost no effect here.'],
 ['Upper nose',865,366,900,382,175.8,147,147,'The nose darkens by about 29. Compare the door to see the effect of light direction.'],
 ['Bumper',725,409,778,419,194.1,177.9,177.9,'The bumper darkens by about 16. It responds less than the narrow stripe under the badge.'],
 ['Door scoop',436,364,456,392,83.4,138.2,138.2,'The stripe darkens while the door gains about 55. A global exposure cut cannot do this.'],
 ['Rim',544,397,567,472,62.1,113.3,113.3,'More light reaches the spokes, raising the reading by about 51. Check light direction before choosing a brighter metal.'],
 ['Endplate',582,490,597,509,35.1,70.5,36.5,'Side light lifts the splitter endplate. Disabling wear alone drops the reading by about 34. Check its mask first.']
]
let rid=0,li=1
function showROI(){
 const [t,x,y,r,b,...rest]=readings[rid],box=$('#roi')
 box.style.left=x/12.8+'%';box.style.top=y/7.2+'%';box.style.width=(r-x)/12.8+'%';box.style.height=(b-y)/7.2+'%'
 plain('roi-note',t+' · '+(r-x)+' × '+(b-y)+' px')
 plain('sun-note',rest[3])
 select($('#rois'),rid)
 all('.sunrow').forEach(row=>all('span',row).forEach((s,i)=>s.classList.toggle('pick',i===li+1)))
}
readings.forEach((d,i)=>{
 const b=document.createElement('button');b.type='button';b.className='sunrow'
 for(const txt of [d[0],...d.slice(5,8).map(v=>v.toFixed(1))]){
  const span=document.createElement('span');span.textContent=txt;b.append(span)
 }
 b.onclick=()=>{rid=i;showROI()}
 $('#rois').append(b)
})
tabs('sun-tabs',suns.map(s=>s[0]),i=>{
 li=i;push('sun-img','sun-'+suns[i][1]+'.png','Sonoma test · '+suns[i][0]);showROI()
},1)
function tally(){plain('checked',all('.checks input:checked').length+' / '+all('.checks input').length)}
all('.checks input').forEach(c=>c.onchange=tally)
$('#reset').onclick=()=>{all('.checks input').forEach(c=>c.checked=false);tally()}
tally()
const topnav=all('.bar nav a')
function follow(){
 const y=$('.bar').offsetHeight+60
 let last=-1
 topnav.forEach((link,i)=>{if($(link.hash).getBoundingClientRect().top<=y)last=i})
 topnav.forEach((link,i)=>{link.classList.toggle('on',i===last);if(i===last)link.setAttribute('aria-current','location');else link.removeAttribute('aria-current')})
}
window.addEventListener('scroll',follow,{passive:true});window.addEventListener('resize',follow);follow()
const reader=$('#reader'),body=$('#doc-body'),historyDocs=[]
let current='',previousHash='',trigger=null
function loadDoc(key,scroll=0){
 const doc=byId('article-'+key)
 if(!doc)return
 current=key;body.replaceChildren(doc.content.cloneNode(true));plain('reader-title',doc.dataset.label)
 const alternate=reader.querySelector('.language')
 if(alternate)alternate.hash='doc-'+key
 $('#goback').hidden=!historyDocs.length
 all('img[data-src]',body).forEach(img=>{img.src=src(img.dataset.src)})
 all('pre code',body).forEach(code=>{
   const b=document.createElement('button');b.type='button';b.className='copycode';b.textContent='Copy'
   b.onclick=async()=>{
     let copied=false
     try{await navigator.clipboard.writeText(code.textContent);copied=true}
     catch{const r=document.createRange();r.selectNodeContents(code);const sel=getSelection();sel.removeAllRanges();sel.addRange(r)
       try{copied=document.execCommand('copy')}catch{}
     }
     b.textContent=copied?'Copied':'Text selected';setTimeout(()=>b.textContent='Copy',2200)
   }
   code.parentElement.append(b)
 })
 if(!reader.open)reader.showModal()
 $('#close').focus({preventScroll:true});reader.scrollTop=scroll
}
function closeDoc(){
 if(!reader.open)return
 reader.close();historyDocs.length=0;current=''
 if(trigger&&trigger.isConnected)trigger.focus({preventScroll:true})
 trigger=null
 if(location.hash.startsWith('#doc-'))history.replaceState(null,'',location.pathname+location.search+previousHash)
}
document.addEventListener('click',e=>{
 if(reader.open && e.target.closest('a[href="#top"]') && !e.metaKey && !e.ctrlKey && !e.shiftKey)closeDoc()
 const a=e.target.closest('a[href^="#doc-"]');if(!a||e.metaKey||e.ctrlKey||e.shiftKey)return
 const key=a.hash.slice(5);if(!byId('article-'+key))return
 e.preventDefault()
 if(reader.open){
  if(key===current)return
  historyDocs.push([current,reader.scrollTop])
 }else{
  trigger=a;previousHash=location.hash
 }
 loadDoc(key)
})
function sectionDoc(){
 if(location.hash.startsWith('#doc-'))loadDoc(location.hash.slice(5))
 else if(reader.open)closeDoc()
}
$('#goback').onclick=()=>{const last=historyDocs.pop();if(last)loadDoc(...last)}
$('#close').onclick=closeDoc
reader.addEventListener('cancel',e=>{e.preventDefault();closeDoc()})
reader.addEventListener('click',e=>{if(e.target!==reader)return
 const box=reader.getBoundingClientRect()
 if(e.clientX<box.left||e.clientX>box.right||e.clientY<box.top||e.clientY>box.bottom)closeDoc()
})
// The image pair shares a body-mounted camera. Only the split position changes.
const travelRange=$('#travel input')
const travelBtns=all('#travel-states button')
const markTravel=()=>travelBtns.forEach(b=>active(b,Number(b.dataset.cut)===travelRange.valueAsNumber))
for(const b of travelBtns)b.onclick=()=>{
 travelRange.value=b.dataset.cut
 travelRange.dispatchEvent(new Event('input'))
}
travelRange.addEventListener('input',markTravel)
for(const kind of ['pointerdown','pointermove','pointerup','dblclick'])travelRange.addEventListener(kind,markTravel)
const spring=$('#spring-k'), lever=$('#lever-l')
const rateBtns=all('#rate-tabs button')
function wheelRate(){
 const l=lever.valueAsNumber,k=spring.valueAsNumber
 const valid=[lever,spring].every(x=>Number.isFinite(x.valueAsNumber)&&x.validity.valid)
 rateBtns.forEach(b=>active(b,l===Number(b.dataset.lever)))
 const kw=k*9.80665/(l*l)
 plain('wheel-k',valid?kw.toFixed(kw<1?3:1):'—')
 plain('wheel-z',valid?(1000/kw).toFixed(kw>50000?4:2):'—')
 plain('rate-info',valid?'L = wheel travel ÷ spring travel. Quasi-static main spring estimate only.':'Enter a spring rate from 0.1 to 200 kgf/mm and leverage from 0.1 to 10.')
}
for(const b of rateBtns)b.onclick=()=>{lever.value=b.dataset.lever;wheelRate()}
for(const x of [lever,spring])x.addEventListener('input',wheelRate)
wheelRate()
window.addEventListener('hashchange',sectionDoc);sectionDoc()
})()

{
  const link = document.querySelector('.language')
  if (link) {
    const sync = () => { link.hash = location.hash }
    sync()
    addEventListener('hashchange', sync)
  }
}
