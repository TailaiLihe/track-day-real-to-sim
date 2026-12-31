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
 const desc=isPlain?'光泽素面':'恢复碳纹'
 push('hood-left',v[0],desc+'，旧机盖孔口下方反光扭曲')
 push('hood-right',v[1],desc+'，恢复母面后反光连续')
 all('[data-hood]').forEach(btn=>active(btn,b===btn))
})
const presets={a1:[212,640,'',''],a2:[1440,640,480,80]}
const calcFields=all('.fields input')
let calcSource='example'
function showScale(){
 plain('calc-kind',calcSource==='local'?'当前照片':calcSource==='demo'?'159 侧视渲染':calcSource==='manual'?'手动输入':'虚构翼端示例')
 const [sp,tg,r,l]=calcFields.map(i=>Number(i.value))
 const ok=n=>Number.isFinite(n)&&n>0
 const fmt=n=>!ok(n)?'—':n>99999||n<.01?n.toExponential(2):Number(n.toFixed(2)).toString()
 const rc=ok(sp)&&ok(tg)&&ok(sp/tg),sc=ok(r)&&ok(l)&&ok(r/l)
 plain('ratio',rc?fmt(sp/tg)+'×':'—');plain('density',sc?fmt(r/l):'—')
 plain('span',sc&&ok(sp)?fmt(sp/(r/l)):'—')
 const hint=!rc?'原片和成片跨度都需为正数。':sp<tg?'这个特征需要放大，优先找更近的原片。':'像素覆盖足够，再检查焦点和遮挡。'
 plain('scalehint',hint+(sc?'仅适用于紧邻、同面、同向的标尺。':'缺少有效标尺，只比较图像跨度。'))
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
 const xy=pts.map((v,i)=>'AB'[i]+' ('+v.map(x=>x.toFixed(1)).join(', ')+')').join('　')
 plain('photo-note',w+' × '+h+' px　'+(xy?xy+'。':'')+
   (pts.length<2?'请点选'+(pts.length?'终点 B。':'起点 A。'):distance?'再点一次开始新测量。':'两点重合，请重新点选。'))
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
 measure.alt=url?'当前本机照片':'159 侧视渲染，两轮中心约相距 700 像素'
 measure.src=url||src(example)
 plain('photo-id',url?'本机照片 · 仅本页查看':'159 · J2 侧视渲染 © Tailai Lihe')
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
  plain('photo-note','请用 35 MB 以内的 JPG、PNG 或 WebP。当前图片未改变。');return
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
  if(ticket===generation)plain('photo-note','浏览器无法解码。请另存同尺寸 JPG、PNG 或 WebP 后重试。当前图片未改变。')
 }
}
readout()
const items=[
 ['翼子板','轮后要有真正的凹面','16　/　前轮后缘',2,[
 ['旧白模','arch-before.jpg','旧白模的轮眉后侧仍然鼓满。把纹路涂黑，侧视依然看不到切入的轮廓。'],
 ['新白模','arch-clay.jpg','沿轮后切出内凹，保留接近水平的三角平台。即使关掉碳纹与金线，仍能读出切口。'],
 ['装车材质','arch-weave.jpg','侧面看像两条金线。换到斜上方看，会发现薄膜贴在三角平台的边缘。']
 ],'按旧白模、新白模、装车材质的顺序比较。先确认截面，再检查贴膜有没有悬空。'],
 ['制动','凸出来的大部分是盘帽','E2　/　F958',1,[
 ['排演白模','brake-clay.png','白模只用来看装配关系。这是早期排演，制动件细节还没有定稿。'],
 ['无垫片','brake-off.webp','垫片随轮圈拆下，留下银色的盘帽。注意摩擦带的环形磨痕与轮拱里的脏污。'],
 ['有垫片','brake-on.webp','加回一片 10 mm 垫片。观察中心黑色薄片，别把整个轴向凸起都算成垫片。']
 ],'检查旋转层级时把轮子转 90°。盘和轮圈一起转，卡钳仍跟随转向节。'],
 ['塔顶','看不见的中心孔','V7　/　机舱装配',0,[
 ['整装','tower-dressed.jpg','左下角只露出一部分白色塔身，中心孔被上方饰板挡住。撑杆下的空滤盒留有一条凹槽。'],
 ['移开饰板','tower-open.jpg','拆去覆盖件可以看见圆孔和筋条。看左下和右上两个固定点，两侧基准仍保持对称。']
 ],'拆件照用来建内部，整装照用来定遮挡。先放塔顶和撑杆，再给空滤盒做让位。'],
 ['底盘','两条排气管中间缺了什么？','B10　/　中央隔热件',1,[
 ['U01','floor-before.jpg','两根排气之间，能看到不该露出的深色地板。只看左右护板很容易漏掉中间这一片。'],
 ['U02','floor-after.jpg','补上隔热瓦压筋与相邻板件。朝上采样 309 条线，先撞到舱内地板的从 273 条降为 0。']
 ],'同机位检查隔热瓦边缘和螺钉周围是否仍能看见地板。'],
 ['方向盘','取下盘圈，原厂按键留下','V10.2　/　驾驶位',0,[
 ['装上','steering-on.jpg','按车主指定的 300 mm 外径重做盘圈，复核辐条、快拆与驾驶视角的仪表遮挡。'],
 ['取下','steering-off.jpg','盘圈和辐条离开柱端，原厂两组按键、拨片、红钮与底座仍在原位。']
 ],'切换装卸时，173 个柱端部件的世界变换保持不变。六孔分布圆为估算。'],
 ['桶椅与尾箱','织带弯了，展开宽度不变','V10.2　/　座舱与尾箱',0,[
 ['EVO 双座','seat.jpg','穿过肩孔向下看，银色六点带在折叠处会显窄。沿横向截面弧线量，全长保持两英寸。'],
 ['拆空尾箱','cargo.jpg','从后方检查裸露的钣金台阶、电瓶位置和固定架。蓝色横杆与前排座椅应在同一坐标系。']
 ],'两张是不同角度。28 段织带共查了 2610 个截面，展开宽度约 50.80 mm。带尾堆叠为静态近似。']
]
let part=0
tabs('parts-nav',items.map(i=>i[0]),i=>{
 part=i
 const [name,title,id,defaultView,options,tip]=items[i]
 plain('part-title',title);plain('part-index','159　/　'+name);plain('part-tip',tip)
 tabs('part-tabs',options.map(t=>t[0]),j=>{
    const [label,file,caption]=options[j]
    push('part-img',file,name+' · '+label+' · '+caption)
    plain('part-id',id+'　·　'+label);plain('part-note',caption)
 },defaultView)
})
$('#next-part').onclick=()=>all('#parts-nav button')[(part+1)%items.length].click()
const paint=[
 ['错误接法','wrong','故意放大清漆上的扰动','把 1300 µm、强度 0.62 的粗起伏接入清漆，第二条灯带变得模糊。这组只为示范错误。'],
 ['干净基线','smooth','让清漆先用未扰动的法线','底层颗粒仍在。先找到清楚的反射边界，再判断亮带的宽度是不是来自漆。'],
 ['独立清漆','separate','让两种法线各自工作','底层颗粒各自进 Normal。清漆从低频到细频串接三档轻微扰动，单独进 Coat Normal。与干净基线相近是预期效果。'],
 ['移动灯卡','moved','反光上移了 23 个像素','只把细灯卡的 Y 坐标从 0.360 m 改到 0.518 m。第 300 列的局部峰值由第 223 行移到第 200 行，漆面参数不变。']
]
tabs('paint-tabs',paint.map(p=>p[0]),i=>{
 const [label,file,title,note]=paint[i]
 push('paint-img',file+'.png',label+' · '+title,'lab');plain('paint-title',title);plain('paint-note',note)
 $('#paint-sight').hidden=i!==3
},2)
$('#marks').onclick=e=>{
 const b=e.currentTarget,show=b.getAttribute('aria-pressed')!=='true'
 active(b,show);all('#roads .sight').forEach(n=>n.hidden=!show)
 b.textContent=show?'隐藏取样点':'显示取样点'
}
const suns=[['A　偏前光','front'],['B　侧光','side'],['C　侧光关磨耗','clean']]
const readings=[
 ['车标下亮带',827,394,883,405,221.4,152.6,152.6,'换成侧光后，车标下的亮带收暗了约 69。移除磨耗对这里几乎没有影响。'],
 ['车鼻上方',865,366,900,382,175.8,147,147,'车鼻比偏前光时暗约 29。和门板一起看，能看出光向的作用。'],
 ['灯下包围',725,409,778,419,194.1,177.9,177.9,'包围收暗约 16。这处对光位的反应比车标下的窄亮带小。'],
 ['车门凹面',436,364,456,392,83.4,138.2,138.2,'车标下方变暗，车门却亮了约 55。整体降低曝光做不到这种变化。'],
 ['轮圈',544,397,567,472,62.1,113.3,113.3,'辐条受光增加，读数提高约 51。先调光位，再决定轮圈是否需要更亮的金属。'],
 ['前铲端板',582,490,597,509,35.1,70.5,36.5,'侧光让端板变亮。只关掉磨耗后读数回落约 34，优先检查这里的蒙版。']
]
let rid=0,li=1
function showROI(){
 const [t,x,y,r,b,...rest]=readings[rid],box=$('#roi')
 box.style.left=x/12.8+'%';box.style.top=y/7.2+'%';box.style.width=(r-x)/12.8+'%';box.style.height=(b-y)/7.2+'%'
 plain('roi-note',t+'　·　'+(r-x)+' × '+(b-y)+' px')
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
 li=i;push('sun-img','sun-'+suns[i][1]+'.png','Sonoma 测试 · '+suns[i][0]);showROI()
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
   const b=document.createElement('button');b.type='button';b.className='copycode';b.textContent='复制'
   b.onclick=async()=>{
     let copied=false
     try{await navigator.clipboard.writeText(code.textContent);copied=true}
     catch{const r=document.createRange();r.selectNodeContents(code);const sel=getSelection();sel.removeAllRanges();sel.addRange(r)
       try{copied=document.execCommand('copy')}catch{}
     }
     b.textContent=copied?'已复制':'文字已选中';setTimeout(()=>b.textContent='复制',2200)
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
 plain('rate-info',valid?'L = 轮心行程 ÷ 弹簧行程。仅估主簧的准静态贡献。':'请输入 0.1 至 200 kgf/mm 的主簧刚度和 0.1 至 10 的杠杆比。')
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
