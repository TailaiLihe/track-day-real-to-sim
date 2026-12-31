'use strict';
const Q=(s,p=document)=>p.querySelector(s), A=(s,p=document)=>Array.from(p.querySelectorAll(s))
const book=JSON.parse(Q('#book').textContent)
const {docs,chapters,images,plates,groups}=book
const main=Q('main'), modal=Q('#light'), searchBox=Q('#searchbox')
const title='Blender 赛道精细建模'
const esc=v=>String(v).replace(/[&<>"']/g, c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))
const pad=n=>('0'+n).slice(-2)
const plate=id=>plates.find(it=>it.id===id)
const indexOf=s=>chapters.findIndex(v=>v[0]===s)
const label=s=>chapters[indexOf(s)]?.[1]||({notice:'配图与来源',readme:'仓库说明',license:'MIT 许可',skill:'Skill 入口',tools:'工具与模板',contents:'章节目录',gallery:'对照图版',home:'首页'}[s]||title)
let page='', heroSlide=0, filter='全部', timer, modalID
function photo(id,cls='',eager=false){
 const [,w,h,alt,scope]=images[id]
 return `<img draggable="false" width="${w}" height="${h}" alt="${esc(alt)}" class="${cls} ${scope}" data-key="${id}" loading="${eager?'eager':'lazy'}">`
}
function fill(el){
 A('img[data-key]',el).forEach(im=>{if(!im.hasAttribute('src'))im.setAttribute('src',images[im.dataset.key][0])})
}
function type(id){return images[id][4]==='lab'?'教学渲染':id.endsWith('-ref')?'车载实拍':'Blender 渲染'}
function credit(id){return images[id][4]==='lab'?'虚构练习图 · MIT':'案例图 © Tailai Lihe'}
function say(t){clearTimeout(timer);Q('#msg').textContent=t;Q('#msg').classList.add('on');timer=setTimeout(()=>Q('#msg').classList.remove('on'),2300)}
function armSliders(root){
 A('.wipe input',root).forEach(r=>{
  const on=()=>{r.parentElement.style.setProperty('--pos',r.value+'%');r.setAttribute('aria-valuetext','左图 '+r.value+'%，右图 '+(100-r.value)+'%')}
  r.oninput=on;on()
 })
}
function wipe(p, pos=45, notes=true){
 const [left,right]=p.frames
 return `<div class="wipe">
  ${photo(right[0],'under',true)}${photo(left[0],'over',true)}
  ${notes?`<span class="tag l">${left[1]}</span><span class="tag r">${right[1]}</span>`:''}
  <i aria-hidden="true"><b><svg width="24" height="16" viewBox="0 0 26 16" fill="none" stroke="currentColor" stroke-width="1.8"><path d="m9 3-5 5 5 5M17 3l5 5-5 5"/></svg></b></i>
  <input type="range" min="0" max="100" value="${pos}" aria-label="拖动比较${left[1]}和${right[1]}">
 </div>`
}
function singleFigure(k,note){return `<figure class="one"><button data-image="${k}" aria-label="放大${esc(note)}">${photo(k)}<span class="tag l">${type(k)}</span><span class="zoom">↗</span></button><figcaption>${esc(note)}<a href="#notice">${credit(k)}</a></figcaption></figure>`}
function examples(id){
 if(id.startsWith('image:')){const key=id.split(':')[1];return singleFigure(key,images[key][3])}
 const p=plate(id)
 if(p.mode==='single')return singleFigure(p.frames[0][0],images[p.frames[0][0]][3])
 return `<figure><div class="cap"><span><b>${esc(p.place)}</b>　${esc(p.ref)}</span>
   <button class="look" data-open="${id}">${p.mode==='wipe'?'拉帘对比':'放大对照'} ↗</button></div>
   <div class="pairs p${p.frames.length}">${p.frames.map(([k,n])=>`<button data-image="${k}" aria-label="放大，${n}">${photo(k)}<span class="tag l">${n}</span><span class="zoom">↗</span></button>`).join('')}</div>
   <figcaption>${p.hint}<a href="#notice">${credit(p.frames[0][0])}</a></figcaption>
 </figure>`
}
const primary=['chase','straight','valley','cut']
function mountHero(){
 const p=plate(primary[heroSlide])
 const hero=Q('#hero')
 hero.innerHTML=`<div class="stripe"><span><i></i> ${p.place.toUpperCase()}</span><span>${p.ref}　 /　${type(p.frames[1][0])}</span></div>
 ${wipe(p,heroSlide===3?48:29)}
 <div class="herocaption"><div class="heroleft"><b>${pad(heroSlide+1)} <small>/ 04</small></b><span>${p.title}</span></div>
 <div class="traverse"><button data-hero="-1" aria-label="上一对">←</button><button data-hero="1" aria-label="下一对">→</button><button data-open="${p.id}" aria-label="放大这一组">↗</button></div></div>`
 armSliders(hero);fill(hero)
}
function home(){
 return `<section class="bound home">
 <div class="heroGrid"><div class="intro">
  <div class="index"><i></i> FIELD GUIDE　/　VOL. 01</div>
  <h1><em>Blender</em><br>赛道精细建模</h1>
  <p>从一圈车载开始，复原弯道的坡度、柏油的磨痕和远处的山脊。用同一机位，检验每一次修改。</p>
  <div class="actions"><a class="go" href="#route">开始阅读 <b>→</b></a><a href="#workshop">动手做一个弯 <span>↗</span></a></div>
  <div class="by">Tailai Lihe <i></i> 15 章　/　26 组图版　/　8 个脚本</div>
 </div><div id="hero"></div></div>
 <div class="titlebar"><h2><small>01—04</small> 从一个问题开始</h2><a href="#gallery">全部图版 ↗</a></div>
 <div class="pick">${[
   ['yellow','路肩为什么侵入了主路','实拍与修前、修后','yellow-ref'],
   ['texture','柏油怎么去掉碎白点','同一测区的亮粒统计','asphalt-new'],
   ['valley','怎样让远山有层次','阴晴两套光照','ridge-sun'],
   ['paint','车漆不对，先改什么','从反射方向找光源','sun-side']
 ].map(([id,q,b,k],i)=>`<button data-open="${id}"><div>${photo(k)}<span class="tag l">${pad(i+1)}</span></div><strong>${q}<i>↗</i></strong><small>${plate(id).place}　/　${b}</small></button>`).join('')}</div>
 <div class="titlebar"><h2><small>01—15</small> 按制作顺序</h2><a href="#tools">工具和模板 ↗</a></div>
 ${library()}
 <div class="endnote"><b>用自己的素材跟做</b><span>离线阅读，独立工作区，保留原始工程。</span><a class="go" href="#readme">安装 Skill ↗</a></div>
 </section>`
}
function lead(code,head,txt){return `<div class="lead"><div class="index"><i></i>${code}</div><h1>${head}</h1><p>${txt}</p></div>`}
function library(){
 return `<div class="library">${groups.map(([start,name],i)=>{
  const end=groups[i+1]?.[0]||chapters.length
  return `<div><h3>${name}</h3><div>${chapters.slice(start,end).map(([slug,t,sub],j)=>`<a href="#${slug}"><span>${pad(j+start+1)}</span><strong>${t}</strong><small>${sub}</small><b>↗</b></a>`).join("")}</div></div>`
 }).join('')}</div>`
}
function contents(){
 return `<section class="bound minor">${lead("CONTENTS　/　15","章节目录","从取证到交付。初次使用可先试第 05 章，做出第一段可编辑的弯道。")}${library()}
 <div class="endnote"><b>附录</b><a href="#readme">仓库说明 ↗</a><a href="#skill">Skill 指令 ↗</a><a href="#notice">来源与许可 ↗</a></div></section>`
}
function filteredPlates(){
 return plates.filter(p=>filter==='全部'||(filter==='实验'?p.place==='虚构弯道':filter==='有实拍'?p.frames.some(([k])=>k.endsWith('-ref')):p.place===filter))
}
function gallery(){
 const list=filteredPlates()
 return `<section class="bound minor">${lead('COMPARISONS　/　26','对照图版','共 48 张项目图、7 张虚构练习图。两处前摄实拍标在图上，其余均为 Blender 画面。')}
 <div class="filters">${['全部','有实拍','Laguna Seca','Sonoma','Thunderhill','跨场对照','实验'].map(n=>`<button data-filter="${n}" aria-pressed="${n===filter}">${n}</button>`).join('')}</div>
 <div class="pick gallery">${list.map(p=>`<button data-open="${p.id}"><div>${photo(p.frames.at(-1)[0])}<span class="tag l">${p.place}</span><span class="tag r">${p.frames.length} 张</span></div><strong>${p.title}<i>↗</i></strong><small>${p.ref}　 /　${p.mode==='wipe'?'可拖动对照':p.mode==='row'?'并排对照':'放大查看'}</small></button>`).join('')}</div></section>`
}
function side(slug){
 return `<aside aria-label="章节导航"><a class="menuTop" href="#contents">全书目录 <b>↗</b></a>
   ${chapters.map(([k,t],i)=>`<a ${slug===k?'aria-current="page"':''} href="#${k}"><small>${pad(i+1)}</small> ${t}</a>`).join('')}
   <a class="rule" href="#readme">使用说明</a><a href="#notice">署名与图版</a>
 </aside>`
}
function article(slug){
 const [name,body]=slug==='license'?['MIT License','<pre class="copyright">'+esc(book.license)+'</pre><p>本许可覆盖原创教程、通用脚本和实验图。案例图请看<a href="#notice">单独的署名与展示范围</a>。</p>']:docs[slug]
 const idx=indexOf(slug), tail=idx>=0?chapters[idx+1]:null, prior=idx>0?chapters[idx-1]:null
 return `<section class="bound read">${side(slug)}
  <article class="prose"><div class="index"><i></i>${idx<0?'APPENDIX　/　'+label(slug):'CHAPTER　'+pad(idx+1)+'　 /　'+label(slug)}</div>
  <h1>${name}</h1><div class="pageTools"><button data-backtop>回到页首 ↑</button><a href="#contents">全书目录 ↗</a></div>
  <div id="insert"></div><div id="lesson">${body}</div>
  <div class="pager"><a href="#${prior?.[0]||'contents'}">←　${prior?.[1]||'目录'}</a><a href="#${tail?.[0]||'home'}">${tail?.[1]||'返回首页'}　→</a></div>
  </article><div id="toc"></div></section>`
}
function nav(){
 const items=A('article h2')
 if(!items.length)return
 Q('#toc').innerHTML='<h3>本章内容</h3>'+items.map((e,i)=>`<a href="#${page}/${i+1}" data-toc="${i}">${esc(e.textContent)}</a>`).join('')+'<button data-backtop>回到页首 ↑</button>'
}
function figureText(){
 A('.examples').forEach(el=>el.innerHTML=examples(el.dataset.plate))
 A('pre:not(.copyright)').forEach(el=>{
   const b=document.createElement('button')
   b.className='copy';b.textContent='复制';b.dataset.copy='1'
   el.appendChild(b)
 })
}
async function copyCode(b){
 const c=b.closest('pre').querySelector('code')
 try{await navigator.clipboard.writeText(c.innerText);say('命令已复制')}
 catch{
  const r=document.createRange();r.selectNodeContents(c)
  const s=window.getSelection();s.removeAllRanges();s.addRange(r)
  say('已选中，请用系统复制快捷键')
 }
}
function sourceLink(path,txt){
 if(path.endsWith('.csv')&&!path.endsWith('sections_by_id.csv'))path=path.slice(0,-4)+'.zh-CN.csv'
 const src=book.inline?'data:text/plain;charset=utf-8,'+encodeURIComponent(path==='LICENSE'?book.license:book.files[path]):path
 return `<a class="download" download="${path.split('/').pop()}" href="${src}">${txt} ↓</a>`
}
function tools(){
 const rows=[
  ["evidence.py","车载选帧与像素预算","capture"],["fit_grid.py","平面配准和残差检查","registration"],
  ["solve_camera.py","单帧相机姿态","pose"],["circuit.py","断面与路肩几何","workshop"],
  ["corner_lab.py","生成 Blender 练习工程","workshop"],["road_check.py","柏油亮粒比例","asphalt"],
  ["review_board.py","离线实拍对照板","review"],["audit_scene.py","复开场景检查","audit"]]
 return `<section class="bound minor">${lead('FIELD KIT　/　08','工具与模板','所有工具在本机运行。脚本放在同一个 scripts 目录中，按各章说明调用。练习输出使用新文件夹。')}
  <div class="actions"><a class="go" href="#readme">安装与依赖 →</a><a href="#skill">查看 Skill 指令 ↗</a></div>
  <h2>补拍清单</h2>${shotList()}
  <h2>算一算原片够不够清楚</h2>${budgetTool()}
  <h2>比较两种锯齿路肩</h2>${teethTool()}
  <h2>检查路肩是否越线</h2>${sectionTool()}
  <h2>脚本下载</h2>
  <p class="note">工具原作 © Tailai Lihe。分发时保留 <a href="#license">MIT 许可</a>（${sourceLink("LICENSE","下载许可全文")}）。独立下载时 corner_lab.py 还需要同目录的 circuit.py，road_check.py 无参示例需要解压包中的图，亦可指定自己的对照图。</p>
  <div class="filelist">${rows.map(([file,t,k])=>`<div>${sourceLink('scripts/'+file,file)}<span>${t}</span><a href="#${k}">使用说明 ↗</a></div>`).join('')}</div>
  <h2>取证与检查表</h2>
  <div class="filelist">${[['shots','现场补拍清单','capture'],['sources','来源与使用范围','route'],['stations','站位与证据','capture'],['sections_by_id','按点号接断面','registration'],['issues','问题与复测','review'],['renders','对照渲染条件','cycles'],['review','沿圈审片用表','review']].map(([s,t,k])=>`<div>${sourceLink('assets/templates/'+s+'.csv',s+'.csv')}<span>${t}</span><a href="#${k}">使用说明 ↗</a></div>`).join('')}</div></section>`
}

function budgetTool(){
 return `<section class="instrument calc" aria-label="照片像素预算">
 <div class="calcap"><b>物件像素预算</b><span>单个物件　/　像素</span></div>
 ${measureBox()}
 <div class="fields">${[['源宽',1317],['源高',256],['目标宽',1920],['目标高',360],['余量倍数',1.25]].map(([k,v],i)=>`<label>${k}<input type="number" value="${v}" min="1" max="${i===4?10:100000}" step="${i===4?.01:1}" inputmode="${i===4?'decimal':'numeric'}"></label>`).join('')}</div>
 <output aria-live="polite"></output><div class="bars"><i></i><i></i></div>
 <small>源宽高只量物件本身。比较最吃紧的方向，再回到原图看边缘有没有失焦或压缩痕。</small></section>`
}
function teethTool(){
 return `<section class="instrument toothlab" aria-label="锯齿断面实验">
 <div class="calcap"><b>锯齿沿程剖面</b><span>三格漆　/　高度夸张示意</span></div>
 <div class="toothfields">
  <label>每格齿数<select><option value="1">1 齿</option><option value="3">3 齿</option><option value="5">5 齿</option></select></label>
  <label>漆块长 <b></b><input aria-label="每格漆块长，毫米" type="range" min="500" max="1800" step="10" value="790"></label>
  <label>齿高 <b></b><input aria-label="齿面峰谷差，毫米" type="range" min="5" max="90" step="1" value="58"></label>
  <label>升坡占比 <b></b><input aria-label="升坡百分比" type="range" min="5" max="75" step="1" value="12"></label>
 </div>
 <svg role="img" aria-label="沿行驶方向的短升长降示意" viewBox="0 0 840 152"></svg>
 <output aria-live="polite"></output><small>沿路量齿距，横跨路面另做凸脊。示意图只画中段，未包含横坡、两端渐变和收尖。</small></section>`
}
function runWidgets(){
 A('.calc').forEach(el=>{
  const update=()=>{
   const ins=A('.fields input',el), [x,y,u,v,m]=ins.map(e=>Number(e.value)), r=Q('output',el), bars=A('.bars i',el)
   if(ins.some(e=>!e.value||!e.validity.valid)){r.textContent='请填写正整数像素，余量 1 到 10 倍。';bars.forEach(i=>i.style.width='0');return}
   const f=Math.max(u/x,v/y), pct=Math.round(m*100)
   const needU=Math.ceil(u*pct/100), needV=Math.ceil(v*pct/100)
   r.innerHTML=`<span>最大放大 <b>${f.toFixed(2)}×</b></span><span>建议源物件至少 <b>${needU} × ${needV}</b></span><strong>${f>1?'补近照':(needU>x||needV>y)?'余量偏紧':'像素够用'}</strong>`
   const basis=Math.max(1,f*m)
   bars[0].style.width=100/basis+'%';bars[1].style.width=100*f*m/basis+'%'
  }
  el.oninput=update;measure(el,update);update()
 })
 A('.pickup').forEach(setupShots)
 A('.crosslab').forEach(setupSection)
 A('.toothlab').forEach(el=>{
  const update=()=>{
   const n=Number(Q('select',el).value),[len,h,p]=A('input',el).map(e=>Number(e.value))
   A('.toothfields label b',el).forEach((b,i)=>b.textContent=[len+' mm',h+' mm',p+'%'][i])
   const period=258/n,top=111-h*.97
   let svg=`<path fill="none" stroke="#c8c7bf" stroke-dasharray="4 4" d="M45 111H823 M45 ${top}H823"/><g font-size="13" font-family="monospace" fill="#343631"><text x="1" y="${top+4}">${h}mm</text><text x="13" y="116">0</text>`
   for(let i=0;i<3;i++){
    const x=46+258*i
    svg+=`<rect x="${x}" y="120" width="258" height="6" fill="${i===1?'#e7e5df':'#e34b2d'}"/><text x="${x+129}" y="145" text-anchor="middle">${len} mm</text>`
    for(let j=0;j<n;j++){
     const xx=x+j*period
     svg+=`<path d="M${xx} 111L${xx+period*p/100} ${top}L${xx+period} 111Z" fill="${i===1?'#d7d6ce':'#f39883'}" stroke="#383b35" stroke-width="1.4"/>`
    }
   }
   Q('svg',el).innerHTML=svg+'</g>'
   Q('output',el).innerHTML=`<span>齿距 <b>${+(len/n).toFixed(1)} mm</b></span><span>升坡长 <b>${+(len*p/(n*100)).toFixed(1)} mm</b></span><span>三格漆共 <b>${n*3} 齿</b></span>`
  }
  el.oninput=update;el.onchange=update;update()
 })
}
function loadPage(){
 const lang=Q('.lang')
 if(lang)lang.hash=location.hash
 if(modal.open)modal.close()
 if(searchBox.open)searchBox.close()
 const [s,sub]=location.hash.slice(1).split('/')
 const slug=Object.hasOwn(docs,s)||['home','gallery','tools','contents','license'].includes(s)?s:'home'
 const built = page===slug && Q('article')
 if(!built){
  releasePhoto();releasePhoto=()=>{}
  page=slug
  main.innerHTML=({home,tools,contents,gallery}[slug]||(()=>article(slug)))()
  document.title=slug==='home'?title+' · Tailai Lihe':label(slug)+' · '+title
  A('[data-nav]').forEach(a=>{a.removeAttribute('aria-current');if(a.dataset.nav===slug||(a.dataset.nav==='contents'&&indexOf(slug)>=0))a.setAttribute('aria-current','page')})
  if(slug==='home')mountHero()
  if(Q('article')){
   figureText();addWiring();nav()
   if(page==='capture'){
    Q('#lesson .figures').insertAdjacentHTML('beforebegin',budgetTool())
    Q('#capture-s3').insertAdjacentHTML('beforebegin',shotList())
   }
   if(page==='workshop')Q('.figures').insertAdjacentHTML('afterend',teethTool())
   if(page==='curbs'){
    Q('#lesson h3').insertAdjacentHTML('afterend',teethTool())
    Q('[data-plate="yellow"]').closest('.figures').insertAdjacentHTML('afterend',sectionTool())
   }
   A('a[data-file]').forEach(a=>{const path=a.dataset.file
    a.href='data:text/plain;charset=utf-8,'+encodeURIComponent(book.files[path])
    a.download=path.split('/').pop()
   })
  }
  runWidgets();exportLesson();fill(main)
 }
 const target=sub&&/^\d+$/.test(sub)?document.getElementById(slug+'-s'+(+sub)):null
 main.focus({preventScroll:true})
 if(target)target.scrollIntoView({block:'start'})
 else window.scrollTo(0,0)
 progress()
}
function progress(){
 const height=document.documentElement.scrollHeight-innerHeight
 Q('#line').style.width=(height<=0?0:Math.min(100,Math.max(0,scrollY/height*100)))+'%'
 let h=-1
 A('article h2').forEach((item,i)=>{if(item.getBoundingClientRect().top<160)h=i})
 A('#toc [data-toc]').forEach(a=>a.classList.toggle('now',+a.dataset.toc===h))
}
let lightIndex=0, tabIndex=0, lightMode='', zoom=1
function lightFrame(){
 const frame=Q('#lightbody'), p=modalID?plate(modalID):null
 const data=p?.frames||[[lightIndex,type(lightIndex)]]
 const selected=data[tabIndex][0]
 Q('#lighttitle').innerHTML=`<span>${p?esc(p.place)+'　/　'+esc(p.ref):type(selected)}</span><strong>${esc(p?p.title:images[selected][3])}</strong>`
 const split= lightMode==='wipe'
 const note=p?.hint||images[selected][3]
 const link=p?`<a href="#${p.page}">读本章 →</a>`:''
 const tab=(k,t)=>`<button data-pick="${k}" aria-pressed="${lightMode===String(k)}">${t}</button>`
 frame.innerHTML=`<div class="lightacts"><div>
 ${p?.mode==='wipe'?tab('wipe','拉帘'):''}${data.length>1?tab('pairs','并排'):''}${data.map((e,i)=>tab(i,e[1])).join('')}</div>
 <div>${!split&&lightMode!=='pairs'?'<button data-zoom="1">适应</button><button data-zoom="2">2×</button><button data-zoom="4">4×</button><button data-zoom="0" title="图中一个像素对应一个 CSS 像素">原尺寸</button>':''}
 ${p?'<button aria-label="上一组" data-group="-1">←</button><button aria-label="下一组" data-group="1">→</button>':''}</div></div>
 <div class="lightstage mode-${lightMode}">
 ${split?wipe(p,50):lightMode==='pairs'?data.map(([key,n])=>`<button class="cell" data-cell="${key}">${photo(key,'',true)}<span>${n}</span></button>`).join(''):photo(selected,'solo',true)}
 </div>
 <div class="lightnote"><span>${esc(note)}</span>${link}</div>
 <div class="footnote"><a href="#notice">${credit(selected)}</a><span>${lightMode==='pairs'?data.length>2?'点图放大 · 窄屏可上下滚动看全部':'点图可单独放大':split?'拖动分界线，也可用方向键':'放大后滚动或拖动检查细节'}</span></div>`
 armSliders(frame);fill(frame)
 if(split){
   const a=images[data[0][0]]
   Q('.wipe',frame).style.setProperty('--ar',a[1]/a[2])
 }
 if(Q('.solo',frame)){
   const area=Q('.lightstage',frame)
   let drag
   area.onpointerdown=e=>{
    if(zoom===1||e.pointerType!=='mouse')return
    drag=[e.clientX+area.scrollLeft,e.clientY+area.scrollTop];area.setPointerCapture(e.pointerId)
   }
   area.onpointermove=e=>{if(drag){area.scrollLeft=drag[0]-e.clientX;area.scrollTop=drag[1]-e.clientY}}
   area.onlostpointercapture=()=>{drag=null}
 }
 zoom=1
}
function openLight(id, key=null){
 modalID=id;lightIndex=key;tabIndex=0
 lightMode=id?(plate(id).mode==='row'?'pairs':plate(id).mode==='wipe'?'wipe':'0'):'0'
 lightFrame()
 if(!modal.open)modal.showModal()
 modal.scrollTop=0
 const control=Q('.wipe input',modal);if(control)control.focus({preventScroll:true})
}
function travel(n){
 if(!modalID)return
 const list=page==='gallery'?filteredPlates():plates
 const i=list.findIndex(p=>p.id===modalID)
 if(list.length>1&&i>=0)openLight(list[(i+n+list.length)%list.length].id)
}
function enlarge(z){
 const im=Q('.solo',modal), box=im.parentNode
 const x=(box.scrollLeft+box.clientWidth/2)/box.scrollWidth
 const y=(box.scrollTop+box.clientHeight/2)/box.scrollHeight
 if(z===1){im.removeAttribute('style');box.classList.remove('big')}
 else{
  if(zoom===1)im.dataset.base=im.getBoundingClientRect().width
  box.classList.add('big')
  im.style.width=(z===0?im.naturalWidth:Number(im.dataset.base)*z)+'px';im.style.maxWidth='none';im.style.maxHeight='none'
 }
 box.scrollLeft=x*box.scrollWidth-box.clientWidth/2
 box.scrollTop=y*box.scrollHeight-box.clientHeight/2
 zoom=z
}
function searchDocs(){
 const term=Q('input',searchBox).value.trim().toLowerCase(), list=[]
 for (const [slug,[t,raw]] of Object.entries(docs)){
  const f=document.createElement('template')
  f.innerHTML=raw
  const v=label(slug)+' '+t+' '+f.content.textContent.replace(/\s+/g,' ')
  const i=v.toLowerCase().indexOf(term)
  if(i<0)continue
  const from=Math.max(0,i-19)
  list.push(`<a href="#${slug}"><b>${esc(label(slug))}　↗</b><small>${from?'…':''}${esc(v.slice(from,from+104))}</small></a>`)
 }
 Q('#results').innerHTML=list.join('')||'<p>没有找到，试试「草」「贴图」或弯号。</p>'
}
function search(){
 if(modal.open)return
 Q('input',searchBox).value='';searchDocs();searchBox.showModal();Q('input',searchBox).focus()
}
document.addEventListener('click',evt=>{
 const t=evt.target.closest('button,a')
 if(!t)return
 const d=t.dataset
 if (t.getAttribute('href')==='#main'){evt.preventDefault();main.focus({preventScroll:true});scrollTo(0,0);return}
 if('close' in d){t.closest('dialog').close();return}
 if('backtop' in d){if(location.hash.includes('/'))location.hash=page;else scrollTo(0,0)}
 if('copy' in d)copyCode(t)
 if('hero' in d){heroSlide=(heroSlide+primary.length+Number(d.hero))%primary.length;mountHero();Q('[data-hero="'+d.hero+'"]').focus({preventScroll:true})}
 if('open' in d)openLight(d.open)
 if('image' in d){
  const ref=t.closest('[data-plate]')?.dataset.plate
  if(ref&&plate(ref)){modalID=ref;tabIndex=plate(ref).frames.findIndex(p=>p[0]===d.image);lightMode=String(tabIndex);lightFrame();modal.showModal()}
  else openLight(null,d.image)
 }
 if('group' in d)travel(+d.group)
 if('zoom' in d)enlarge(+d.zoom)
 if('cell' in d){tabIndex=plate(modalID).frames.findIndex(f=>f[0]===d.cell);lightMode=String(tabIndex);lightFrame()}
 if('pick' in d){
  lightMode=d.pick;if(/^\d+$/.test(d.pick))tabIndex=Number(d.pick)
  lightFrame();Q('[data-pick="'+lightMode+'"]',modal).focus({preventScroll:true})
 }
 if('filter' in d){filter=d.filter;main.innerHTML=gallery();fill(main);Q('[data-filter="'+filter+'"]').focus({preventScroll:true})}
 if(t.tagName==='A'&&t.getAttribute('href')?.startsWith('#')){
  if(modal.open)modal.close()
  if(searchBox.open)searchBox.close()
  if(t.hash===location.hash){evt.preventDefault();loadPage()}
 }
})
document.addEventListener('keydown',e=>{
 if(e.ctrlKey||e.metaKey||e.altKey||['INPUT','SELECT','TEXTAREA'].includes(e.target.tagName))return
 if(e.key==='/'&&!modal.open&&!searchBox.open){e.preventDefault();search()}
 if(modal.open&&['ArrowLeft','ArrowRight'].includes(e.key))travel(e.key==='ArrowLeft'?-1:1)
})
Q('#find').onclick=search
Q('input',searchBox).oninput=searchDocs
window.addEventListener('hashchange',loadPage)
window.addEventListener('scroll',progress,{passive:true})
window.addEventListener('resize',progress)
if('scrollRestoration' in history)history.scrollRestoration='manual'
function shotList(){
 return `<section id="checklist" class="pickup">
  <div class="calcap"><b>按缺口选要补的照片</b><span>只选仍需补证的项目</span></div>
  <div class="boxbuttons"><button data-essential>先查四项</button><button data-clear>清空</button><button data-share>复制补拍请求</button><strong aria-live="polite"></strong></div>
  <div class="asks">${book.shots.map(q=>`<label><input type="checkbox" value="${esc(q.id)}" ${q.priority==='先查'?'checked':''}><span><b>${esc(q.subject)}</b><small>${esc(q.views)}</small></span></label>`).join('')}</div>
  <div class="shotdesk"><label>要补的弯号与位置 <input type="text" maxlength="100" placeholder="例如 T5 出弯右侧，接近桥前"></label><button data-show>预览文字</button><button data-print>打印选中项</button></div>
  <textarea readonly aria-label="补拍请求预览" hidden rows="7"></textarea>
  <small>仅在本页勾选。换页前请复制或打印，按钮不会发送消息。</small>
 </section>`
}
function setupShots(el){
 const picks=A('[type=checkbox]',el), place=Q('[type=text]',el), output=Q('textarea',el)
 const make=()=>{
  const list=picks.flatMap((opt,i)=>opt.checked?[book.shots[i]]:[])
  Q('strong',el).textContent=`选了 ${list.length} / ${picks.length} 项`
  output.value=(place.value.trim()?place.value.trim()+' · ':'')+'赛道补拍清单\n'+
      (list.length?list.map((s,i)=>`${i+1}. ${s.subject}｜${s.views} 用来核对${s.decision}。`).join('\n')+
      '\n请优先发已有原片，保留原始像素，并注明日期、赛道布局和行驶方向。只在获准的静态区域补拍。谢谢！':'还没选项目。')
  Q('[data-share]',el).disabled=Q('[data-print]',el).disabled=!list.length
 }
 el.oninput=make
 Q('[data-essential]',el).onclick=()=>{picks.forEach((v,i)=>v.checked=book.shots[i].priority==='先查');make()}
 Q('[data-clear]',el).onclick=()=>{picks.forEach(v=>v.checked=false);make()}
 Q('[data-show]',el).onclick=ev=>{output.hidden=!output.hidden;ev.currentTarget.textContent=output.hidden?'预览文字':'收起文字'}
 Q('[data-share]',el).onclick=async()=>{
  try{await navigator.clipboard.writeText(output.value);say('已复制补拍清单')}
  catch{output.hidden=false;Q('[data-show]',el).textContent='收起文字';output.select();say('文字已选中，请用系统复制快捷键')}
 }
 Q('[data-print]',el).onclick=()=>{
  Q('#sheet')?.remove()
  const part=document.createElement('section')
  part.id='sheet'
  const printed=document.createElement('p')
  printed.textContent=output.value
  part.append(printed)
  part.append('© 2026 Tailai Lihe　/　Blender 赛道精细建模　·　补拍记录')
  document.body.append(part)
  const reset=()=>{part.remove();window.removeEventListener('afterprint',reset)}
  window.addEventListener('afterprint',reset)
  try{window.print()}catch{reset();say('可复制清单，在系统中打印')}
 }
 make()
}
function measureBox(){
 return `<div class="measure">
  <div class="boxbuttons"><button data-cone>试量车载锥桶</button>
  <button data-upload>选择本地照片</button><button data-clearphoto hidden>移除照片</button>
  <input type="file" accept="image/jpeg,image/png,image/webp" aria-label="选择一张照片" hidden></div>
  <small>支持 JPEG、PNG、WebP。照片只在当前页面读取，既不上传也不写入手册。</small>
  <div class="roiInfo" role="status"></div>
  <div class="roimap" hidden><img alt="选择在照片中要测量的区域" draggable="false"><div></div></div>
  <small class="roihint" hidden>从一角拖到对角，或直接在下方输入源宽高。缩略预览有取整误差。</small>
 </div>`
}
let releasePhoto=()=>{}
function measure(el,update){
 const panel=Q('.measure',el), dest=Q('.roimap',panel), layer=Q('div',dest)
 const file=Q('input[type=file]',panel), info=Q('.roiInfo',panel), fields=A('.fields input',el)
 const clear=Q('[data-clearphoto]',panel), hint=Q('.roihint',panel)
 let token=0, url, start, preview, box
 function reset(){
  ++token
  if(url)URL.revokeObjectURL(url)
  url=null;start=null;preview=null;box=null
  dest.hidden=clear.hidden=hint.hidden=true
  layer.hidden=true;info.textContent='';file.value=''
  Q('img',dest).removeAttribute('src')
 }
 releasePhoto=reset
 function select(x,y,w,h){
  const a=preview.naturalWidth,b=preview.naturalHeight
  box={x,y,w,h}
  fields[0].value=w;fields[1].value=h
  info.textContent=`${a} × ${b} px　/　x ${x}　y ${y}　/　选区 ${w} × ${h} px`
  layer.style.cssText=`left:${100*x/a}%;top:${100*y/b}%;width:${100*w/a}%;height:${100*h/b}%`
  layer.hidden=false;update()
 }
 async function load(localFile){
  reset()
  const turn=token
  if(localFile&&(!['image/jpeg','image/png','image/webp'].includes(localFile.type)||localFile.size>40*1024*1024)){
   info.textContent='请使用不超过 40 MiB 的 JPEG、PNG 或 WebP。';return
  }
  const im=Q('img',dest)
  try{
   info.textContent='读取像素中…'
   im.src=localFile?(url=URL.createObjectURL(localFile)):images['cones-ref'][0]
   await im.decode()
   if(turn!==token)return
   if(!im.naturalWidth||im.naturalWidth>100000||im.naturalHeight>100000)throw Error()
   preview=im
   dest.hidden=clear.hidden=hint.hidden=false
   hint.textContent=(localFile?'':'Sonoma T11 前摄实拍 © Tailai Lihe，仅随教程展示。')+'在图上拖出新选区，也能手填源宽高。缩略预览有取整误差。'
   if(!localFile&&im.naturalWidth===1440&&im.naturalHeight===810){
    fields[2].value=72;fields[3].value=96;fields[4].value=1.25
    select(458,485,52,71)
   }else select(0,0,im.naturalWidth,im.naturalHeight)
  }catch{
   if(turn===token){reset();info.textContent='无法读取这张图。请改用普通 8 位静帧。'}
  }
 }
 const coords=e=>{
  const d=dest.getBoundingClientRect(), clamp=v=>Math.max(0,Math.min(1,v))
  return [Math.round(clamp((e.clientX-d.left)/d.width)*preview.naturalWidth),
          Math.round(clamp((e.clientY-d.top)/d.height)*preview.naturalHeight)]
 }
 const drag=e=>{
  if(e.pointerId!==start?.pointerId||!preview)return
  const [x,y]=coords(e),[u,v]=start.xy,w=Math.abs(u-x),h=Math.abs(v-y)
  if(w>0&&h>0)select(Math.min(x,u),Math.min(y,v),w,h)
 }
 dest.onpointerdown=e=>{
  if(e.button!==0||!preview||!e.isPrimary)return
  dest.setPointerCapture(e.pointerId)
  start={xy:coords(e),pointerId:e.pointerId}
 }
 dest.onpointermove=drag
 dest.onpointerup=e=>{drag(e);start=null}
 dest.onlostpointercapture=()=>{start=null}
 Q('[data-cone]',panel).onclick=()=>load()
 Q('[data-upload]',panel).onclick=()=>file.click()
 file.onchange=()=>{if(file.files.length)load(file.files[0])}
 clear.onclick=()=>{reset();fields.forEach(i=>i.value=i.defaultValue);update()}
 for(const field of fields.slice(0,2))field.oninput=()=>{
  if(preview&&box){
   layer.hidden=true;box=null
   info.textContent='已改用手填宽高。重新框选可同步尺寸。'
  }
 }
}

function sectionTool(){
 return `<section class="instrument crosslab" aria-label="路肩相对路缘的横断面">
  <div class="calcap"><b>右路缘是零点</b><span>Sonoma T5　/　毫米</span></div>
  <div class="boxbuttons"><button type="button" data-profile="fixed">修订断面</button>
  <button type="button" data-profile="fault">模拟越线</button></div>
  <svg viewBox="0 0 780 255" role="img" aria-label="从车道指向草地，横断面高度夸张，正偏距朝右"></svg>
  <div class="crossfields">
   <label>白线退距 <b></b><input type="range" min="0" max="160" value="85" aria-label="白线退距，毫米"></label>
   <label>起坡偏距 <b></b><input type="range" min="-300" max="80" value="9" aria-label="起坡相对路缘的偏距，毫米"></label>
   <label>路缘到峰顶 <b></b><input type="range" min="0" max="140" value="100" aria-label="相对路缘的峰高，毫米"></label>
  </div>
  <output aria-live="polite"></output>
  <small>宽度 1160 mm，白线宽 130 mm。朝草地为正，负的间隔代表搭接。以同里程路缘为高度零点，图中高度放大约 3 倍。模拟越线只演示偏距符号，未复原旧版全段。偏距为负的断面不可交给练习脚本。</small>
  <div class="bendexport"><a data-bend download="guide-bend.json">下载练习参数 ↓</a><small data-expnote></small></div>
  <details class="bendrun"><summary>把这两种路肩放进 Blender</summary><small>将下载的 guide-bend.json 放在练习副本的技能根目录，按顺序执行。脚本从零生成一段虚构弯道。先数齿，再看右黄肩。输出请用新目录。</small><pre><code></code><button class="copy" data-copy="1">复制</button></pre><small>练习方法和引擎路径见 <a href="#workshop">第 05 章</a>。控制尺寸按弧长取整，实际齿距以检查报告为准。</small></details>
 </section>`
}
function setupSection(el){
 const sliders=A('input',el), graph=Q('svg',el), answer=Q('output',el)
 function set(v){sliders.forEach((s,i)=>s.value=v[i]);draw()}
 const fmt=n=>n>0?'+'+n:String(n)
 function draw(){
  const [i,g,h]=sliders.map(s=>+s.value)
  const start=180+.42*g, end=start+.42*1160, peak=start+.42*.6*1160
  const Y=y=>201-1.21*h*y
  const left=180-(130+i)*.42, right=180-i*.42
  const edge=180, w=right-left
  const points=shoulderProfile.map(([f,v])=>[start+f*(end-start),Y(v)].join(',')).join(' ')
  A('.crossfields b',el).forEach((b,j)=>b.textContent=[i,fmt(g),h][j]+' mm')
  const fsvg=`<rect x="0" y="201" width="180" height="25" fill="#3b4042"/>
  <rect x="180" y="201" width="600" height="25" fill="#828e58"/>
  <rect x="${left}" width="${w}" y="193" height="12" fill="#fffcf6" stroke="#8a8981"/>
  <polygon points="${points}" fill="#efba54" stroke="#815c20" stroke-width="2"/>
  <path d="M0 201H780 M180 28V229" fill="none" stroke="#49524f" stroke-dasharray="6 5" stroke-width="1.6"/>
  <path d="M${peak} ${Y(1)}V201 M${peak-6} ${Y(1)}h12 M${peak-6} 201h12" stroke="#171815" fill="none" stroke-width="2"/>
  ${g<0?`<rect x="${start}" y="192" width="${edge-start}" height="34" fill="#d7301180"/>`:''}
  <path d="M${left+w/2} 191V130H17 M${start} 201V78H322" fill="none" stroke="#52534b"/>
  <g fill="#202521" font-weight="550" font-size="19">
  <text x="180" y="20" text-anchor="middle">路缘 0</text>
  <text x="16" y="120">白线</text><text x="16" y="150" font-size="16">${fmt(-i-130)} 至 ${fmt(-i)}</text>
  <text x="187" y="67">起坡 ${fmt(g)}</text>
  <text x="${peak+11}" y="${h>50?Y(1)+42:145}">${h} mm</text>
  <text x="16" y="249">← 主路</text><text x="763" y="249" text-anchor="end">草地 →</text></g>`
  graph.innerHTML=fsvg
  const gap=g+i, cross=Math.max(0,-g)
  answer.innerHTML=`<span>白线外沿到起坡 <b>${fmt(gap)} mm</b></span><span>侵入铺装 <b>${cross} mm</b></span><strong>${g<0?gap<0?'越过白线外沿':'已侵入铺装':g===0?'恰好在路缘':'从草侧起坡'}</strong>`
  for (const b of A('[data-profile]',el)) {
   b.setAttribute('aria-pressed',String(i===85&&h===100&&g===(b.dataset.profile==='fixed'?9:-170)))
  }
 }
 Q('[data-profile="fault"]',el).onclick=()=>set([85,-170,100])
 Q('[data-profile="fixed"]',el).onclick=()=>set([85,9,100])
 el.oninput=draw;draw()
}
const shoulderProfile=[[0,0],[.07,.13],[.32,.63],[.60,1],[.85,.80],[.96,.32],[1,0]]
function syncExport(){
 const strip=Q('.toothlab'), edge=Q('.crosslab')
 if(!strip||!edge)return
 const button=Q('[data-bend]',edge), note=Q('[data-expnote]',edge)
 const [i,g,h]=A('input',edge).map(s=>+s.value)
 const n=+Q('select',strip).value,[len,ampl,pct]=A('input',strip).map(e=>+e.value)
 if(g<0||h===0){
  button.removeAttribute('href')
  button.setAttribute('aria-disabled','true')
  note.textContent=g<0?'起坡点侵入主路。移回路缘或草侧后可下载。':'演示需要可见的凸脊。请把峰顶调高。'
  return
 }
 const payload={
  closed:false,line_m:.13,inset_m:i/1000,
  curbs:[
   {side:'R',start_m:6,end_m:32,kind:'saw',width_m:1.04,height_m:ampl/1000,
    pitch_m:len/(n*1000),teeth_per_paint:n,taper_m:1.3,rise:pct/100},
   {side:'R',start_m:34,end_m:54,kind:'raised',width_m:1.16,height_m:h/1000,
    first:'Yellow',taper_m:1.55,pitch_m:1,gap_m:g/1000,height_base:'edge',profile:shoulderProfile}],
  markers:[9,12,33,36].map(s=>({s_m:s,side:'L',outside_m:.53,size_m:.36}))
 }
 button.href='data:application/json;charset=utf-8,'+encodeURIComponent(JSON.stringify(payload,null,2)+'\n')
 button.removeAttribute('aria-disabled')
 note.textContent='虚构右弯 · 每格 '+n+' 齿，黄肩峰高 '+h+' mm。只导出这两组练习参数。'
}
function exportLesson(){
 if(!Q('.crosslab'))return
 const base='blender -b --factory-startup --disable-autoexec -t 4 --python-exit-code 1 --python scripts/corner_lab.py -- --source work/guide'
 Q('.bendrun code').textContent=['python3 scripts/circuit.py demo --layout guide-bend.json --out-dir work/guide',
  'python3 scripts/circuit.py check work/guide',
  base+' --out-dir work/view-saw --view profile --station 13.75',
  base+' --out-dir work/view-yellow --view detail --station 37.2 --save'].join('\n')
 for(const w of A('.toothlab,.crosslab')){
  w.addEventListener('input',syncExport);w.addEventListener('change',syncExport)
  w.addEventListener('click',syncExport)
 }
 syncExport()
}

const wiring={
 asphalt:{
  after:'#asphalt-s2', title:'柏油的四条接线', dest:'材质 · Laguna Seca',
  paths:[
   ['底色','c','Image Texture|底色图 · sRGB|Color','RGB to BW|Map Range 加色带|Color Ramp 颜色','Principled BSDF|Base Color|Metallic 0','先断开积胶和磨耗。映射亮度 0.021–0.115 后再上色，白线另做。','压低色带亮端。颗粒明暗还在，满地白点应该减少。'],
   ['高光','v','Image Texture|粗糙度 · Non-Color|Color','Map Range|0.35–0.944|0.732–0.879','Principled BSDF|Roughness|结果限制在 0–1','映射后用 Math 节点叠加补丁和轮迹蒙版，再钳制。','固定底色，单独切换轮迹区的 −0.015，斜光下反射带应稍微变窄。'],
   ['切线法线','n','Normal Map|Tangent · 指定 UV|Normal','Bump|Normal|Normal','Principled BSDF|Normal|只改着色','将 Non-Color 法线贴图接 Normal Map 的 Color。Bump 的另一个输入 Height 接细粒高度。','先把 Bump 的 Strength 归零，观察切线法线。再恢复细粒，检查掠射光有没有碎闪。'],
   ['细粒高度','h','Image Texture|灰度图 · Non-Color|Color','Bump|Height|Normal','Principled BSDF|Normal|不改路肩几何','同一个 Bump 同时接收切线法线和高度。Distance 在米制场景试 0.000617，强度从低往上调。','转动侧光，检查颗粒明暗是否翻转。高差影响剪影和轮胎时，改网格。']
  ]
 },
 vehicle:{
  after:'#vehicle-s5',title:'银底和清漆分别接线',dest:'材质 · 159 GR Supra',
  paths:[
   ['银底 A','h','Voronoi Texture|3D · F1 · 951|Color','Bump|Height · 89 µm|Normal','Principled A|Normal|颗粒反射','在 Bump 填 Distance 0.000089 m、Strength 0.047。Normal 接银底，独立保留清漆法线。','把最终的 Mix Shader 系数设为 0，单独观察较窄的银底高光。'],
   ['银底 B','h','Noise Texture|3D · Scale 191|Fac','Bump|Height · 105 µm|Normal','Principled B|Normal|颗粒反射','噪声 Detail 2.5、Roughness 0.589。Bump 用 0.000105 m、Strength 0.021。','把最终的 Mix Shader 系数设为 1。银底反射应比 A 宽，清漆里的窗框仍然清楚。'],
   ['清漆','n','Geometry|平滑表面|Normal','Bump × 3|低 → 中 → 细|Normal','Principled A / B|Coat Normal|共用一条链','前一级的 Normal 输出接后一级的 Normal 输入。三层各自的 Noise Fac 进对应 Height。最后一个输出分接 A 和 B 的 Coat Normal。','临时把 Geometry 的 Normal 直通两个 Coat Normal。长亮带变直时，再逐档恢复。'],
   ['合成','s','Principled A / B|各自带清漆|两路 BSDF','Mix Shader|先 A 后 B|Fac 0.515','Material Output|Surface|单层表面','用 Mix Shader 混两路着色器，A、B 的 Coat Weight 均为 0.91。','用侧面护墙作长反光。若高光断点始终固定在接缝，回查法线和拓扑。']
  ]
 },
 landscape:{
  after:'#landscape-s3',title:'草叶怎样接收背光',dest:'材质 · Sonoma',
  paths:[
   ['漫反射方向','n','Geometry|世界空间|Normal','Mix · Vector|混入世界向上|Normalize','Principled BSDF|Normal|仅反射分支','A 接法线，B 填 (0, 0, 1)。在案例中用 0.715 混合，再经过 Vector Math 的 Normalize。','将混合系数调回 0 看暗点是否增加。若整坡亮成一块，查叶片自发光与草底。'],
   ['叶片透光','s','叶片底色|保留叶尖色差|Color','Translucent BSDF|Color|BSDF','Mix Shader|第二个 Shader|保留叶片法线','让 Translucent 的 Normal 保持默认，或接原本的叶片法线。上一路的向上混合仅给 Principled。','用同一簇草试正逆光。背光叶片应透出浅色，根部还能看见阴影。'],
   ['合成','s','两路 BSDF|反射在前，透光在后|Shader','Mix Shader|Fac 0.266|Shader','Material Output|Surface|先关自发光','沿用同一草簇、种子和灯光，在 0 和 0.266 之间做对照。案例数字只适用于当时的光线。','查看放大原图的亮点与暗点数量，再看行驶时有没有一闪一闪的黑点。']
  ]
 },
 air:{
  after:'#air-s1',title:'世界节点里的天空与补光',dest:'世界 · Thunderhill',
  paths:[
   ['取样方向','n','Texture Coordinate|世界节点|Generated','Vector Rotate|绕 Z 旋转|Vector','Environment Texture|Vector|HDR 环境图','使用世界环境的取样方向。案例以 Z 轴旋转 0.71 rad。照明与可见天空共用同一方向。','在一颗镜面球和一根竖杆上检查太阳与影子方位，避免把取样角当太阳方位。'],
   ['环境补光','c','环境图|线性 HDR|Color','Vector Math|Minimum 再 Multiply|线性颜色','Mix · Color|A|基础环境','Minimum 与 (6, 6, 6) 逐通道取小，再乘 (1.008, 0.983, 0.964)。B 接下一节的云天颜色。','暂时关闭额外 Sun。若地面还有很硬的第二道影子，先处理环境图中的直射亮区。'],
   ['射线权重','v','Light Path|相机与光泽|两路标记','Math|光泽乘权再 Add|Clamp','Mix · Color|Factor|0 取 A，1 取 B','权重等于 Is Camera Ray 加 0.416 倍 Is Glossy Ray，最后限制到 0–1。','前摄应该能看到完整的云形。降低光泽权重时，留意漆面反射，别同时动太阳。'],
   ['输出','w','Mix · Color|A 补光，B 天空|Result','Background|Color|Strength 0.948','World Output|Surface|世界输出','按上述支路连接，天空只输出一次。额外 Sun 属于场景灯物体，不接在世界节点里。','在同一张图同时看杆影、天空和玻璃反光。三者方向一致后再做薄雾。']
  ]
 }
}

function addWiring(){
 const spec=wiring[page]
 if(!spec)return
 const label='wire-'+page
 const title=esc(spec.title)
 const target=Q(spec.after)
 const el=document.createElement('section')
 el.className='wiring'
 el.setAttribute('aria-label',title)
 el.innerHTML=`<div class="wirehead"><b>${title}</b><small>${esc(spec.dest)}</small></div>
  <div class="wirectrl" role="group" aria-label="选择接线分支">${spec.paths.map(([txt],i)=>`<button data-wire="${i}" type="button" aria-controls="${label}">${esc(txt)}</button>`).join('')}</div>
  <div id="${label}" aria-live="polite" aria-atomic="true" class="wireview"></div>`
 target.after(el)
 const draw=(i)=>{
  const [txt,kind,a,b,c,link,test]=spec.paths[i]
  const group=Q('.wireview',el)
  const connector=`<svg aria-hidden="true" viewBox="0 0 40 18" width="40" height="18"><path d="M0 9H37M29 3L37 9 29 15" stroke="currentColor" stroke-width="2" fill="none"/></svg>`
  group.innerHTML=`<div class="wirechain t-${kind}" role="list" aria-label="${esc(txt)}，按信号先后排列">
   ${[a,b,c].map(node=>{
    const [name,detail,pin]=node.split('|')
    return `<div class="wirenode" role="listitem"><div><b>${esc(name)}</b></div><span>${esc(detail)}</span><em>${esc(pin)}</em></div>`
   }).join(connector)}
  </div>
  <div class="testwire"><div><b>接线</b><span>${esc(link)}</span></div>
  <div><b>试片</b><span>${esc(test)}</span></div></div>`
  for(const b of A('[data-wire]',el))b.setAttribute('aria-pressed',String(+b.dataset.wire===i))
 }
 for(const b of A('[data-wire]',el))b.onclick=()=>draw(+b.dataset.wire)
 draw(0)
}

loadPage()
