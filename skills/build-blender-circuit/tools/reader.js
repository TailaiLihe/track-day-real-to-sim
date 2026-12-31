'use strict';
const Q=(s,p=document)=>p.querySelector(s), A=(s,p=document)=>Array.from(p.querySelectorAll(s))
const book=JSON.parse(Q('#book').textContent)
const {docs,chapters,images,plates,groups}=book
const main=Q('main'), modal=Q('#light'), searchBox=Q('#searchbox')
const title='Circuit modeling in Blender'
const esc=v=>String(v).replace(/[&<>"']/g, c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))
const pad=n=>('0'+n).slice(-2)
const plate=id=>plates.find(it=>it.id===id)
const indexOf=s=>chapters.findIndex(v=>v[0]===s)
const label=s=>chapters[indexOf(s)]?.[1]||({notice:'Image credits',readme:'Repository guide',license:'MIT license',skill:'Skill entry point',tools:'Tools and templates',contents:'Chapters',gallery:'Comparison plates',home:'Home'}[s]||title)
let page='', heroSlide=0, filter='All', timer, modalID
function photo(id,cls='',eager=false){
 const [,w,h,alt,scope]=images[id]
 return `<img draggable="false" width="${w}" height="${h}" alt="${esc(alt)}" class="${cls} ${scope}" data-key="${id}" loading="${eager?'eager':'lazy'}">`
}
function fill(el){
 A('img[data-key]',el).forEach(im=>{if(!im.hasAttribute('src'))im.setAttribute('src',images[im.dataset.key][0])})
}
function type(id){return images[id][4]==='lab'?'Practice render':id.endsWith('-ref')?'Onboard':'Blender render'}
function credit(id){return images[id][4]==='lab'?'Practice image · MIT':'Case image © Tailai Lihe'}
function say(t){clearTimeout(timer);Q('#msg').textContent=t;Q('#msg').classList.add('on');timer=setTimeout(()=>Q('#msg').classList.remove('on'),2300)}
function armSliders(root){
 A('.wipe input',root).forEach(r=>{
  const on=()=>{r.parentElement.style.setProperty('--pos',r.value+'%');r.setAttribute('aria-valuetext','Left '+r.value+'%, right '+(100-r.value)+'%')}
  r.oninput=on;on()
 })
}
function wipe(p, pos=45, notes=true){
 const [left,right]=p.frames
 return `<div class="wipe">
  ${photo(right[0],'under',true)}${photo(left[0],'over',true)}
  ${notes?`<span class="tag l">${left[1]}</span><span class="tag r">${right[1]}</span>`:''}
  <i aria-hidden="true"><b><svg width="24" height="16" viewBox="0 0 26 16" fill="none" stroke="currentColor" stroke-width="1.8"><path d="m9 3-5 5 5 5M17 3l5 5-5 5"/></svg></b></i>
  <input type="range" min="0" max="100" value="${pos}" aria-label="Drag to compare ${left[1]} and ${right[1]}">
 </div>`
}
function singleFigure(k,note){return `<figure class="one"><button data-image="${k}" aria-label="Enlarge ${esc(note)}">${photo(k)}<span class="tag l">${type(k)}</span><span class="zoom">↗</span></button><figcaption>${esc(note)}<a href="#notice">${credit(k)}</a></figcaption></figure>`}
function examples(id){
 if(id.startsWith('image:')){const key=id.split(':')[1];return singleFigure(key,images[key][3])}
 const p=plate(id)
 if(p.mode==='single')return singleFigure(p.frames[0][0],images[p.frames[0][0]][3])
 return `<figure><div class="cap"><span><b>${esc(p.place)}</b> ${esc(p.ref)}</span>
   <button class="look" data-open="${id}">${p.mode==='wipe'?'Wipe':'Enlarge'} ↗</button></div>
   <div class="pairs p${p.frames.length}">${p.frames.map(([k,n])=>`<button data-image="${k}" aria-label="Enlarge ${n}">${photo(k)}<span class="tag l">${n}</span><span class="zoom">↗</span></button>`).join('')}</div>
   <figcaption>${p.hint}<a href="#notice">${credit(p.frames[0][0])}</a></figcaption>
 </figure>`
}
const primary=['chase','straight','valley','cut']
function mountHero(){
 const p=plate(primary[heroSlide])
 const hero=Q('#hero')
 hero.innerHTML=`<div class="stripe"><span><i></i> ${p.place.toUpperCase()}</span><span>${p.ref}  / ${type(p.frames[1][0])}</span></div>
 ${wipe(p,heroSlide===3?48:29)}
 <div class="herocaption"><div class="heroleft"><b>${pad(heroSlide+1)} <small>/ 04</small></b><span>${p.title}</span></div>
 <div class="traverse"><button data-hero="-1" aria-label="Previous pair">←</button><button data-hero="1" aria-label="Next pair">→</button><button data-open="${p.id}" aria-label="Enlarge set">↗</button></div></div>`
 armSliders(hero);fill(hero)
}
function home(){
 return `<section class="bound home">
 <div class="heroGrid"><div class="intro">
  <div class="index"><i></i> FIELD GUIDE / VOL. 01</div>
  <h1>Circuit modeling<br>in <em>Blender</em></h1>
  <p>Use one onboard lap to reconstruct a bend’s gradient, worn asphalt and a distant ridge. Check every change from the same camera.</p>
  <div class="actions"><a class="go" href="#route">Start reading <b>→</b></a><a href="#workshop">Build a bend <span>↗</span></a></div>
  <div class="by">Tailai Lihe <i></i> 15 chapters / 26 plates / 8 scripts</div>
 </div><div id="hero"></div></div>
 <div class="titlebar"><h2><small>01—04</small> Start with a question</h2><a href="#gallery">All plates ↗</a></div>
 <div class="pick">${[
   ['yellow','Why does the kerb overlap the track?','Onboard, before and after','yellow-ref'],
   ['texture','What causes white specks on asphalt?','Count bright flecks in a fixed area','asphalt-new'],
   ['valley','How do distant hills gain depth?','Overcast and sunny lighting','ridge-sun'],
   ['paint','Where do paint reflections come from?','Trace a highlight back to the light','sun-side']
 ].map(([id,q,b,k],i)=>`<button data-open="${id}"><div>${photo(k)}<span class="tag l">${pad(i+1)}</span></div><strong>${q}<i>↗</i></strong><small>${plate(id).place} / ${b}</small></button>`).join('')}</div>
 <div class="titlebar"><h2><small>01—15</small> Follow the build</h2><a href="#tools">Tools and templates ↗</a></div>
 ${library()}
 <div class="endnote"><b>Bring your own footage</b><span>Read offline and work on a copy in a separate folder.</span><a class="go" href="#readme">Install skill ↗</a></div>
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
 return `<section class="bound minor">${lead("CONTENTS / 15","Chapters","From gathering evidence to delivery. For a hands-on start, build an editable bend in Chapter 05.")}${library()}
 <div class="endnote"><b>Appendix</b><a href="#readme">Repository guide ↗</a><a href="#skill">Skill instructions ↗</a><a href="#notice">Credits and licenses ↗</a></div></section>`
}
function filteredPlates(){
 return plates.filter(p=>filter==='All'||(filter==='Lab'?p.place==='Practice bend':filter==='With onboard'?p.frames.some(([k])=>k.endsWith('-ref')):p.place===filter))
}
function gallery(){
 const list=filteredPlates()
 return `<section class="bound minor">${lead('COMPARISONS / 26','Comparison plates','48 case images and 7 practice images. The two onboard photographs are labeled. All other views are Blender renders.')}
 <div class="filters">${['All','With onboard','Laguna Seca','Sonoma','Thunderhill','Across circuits','Lab'].map(n=>`<button data-filter="${n}" aria-pressed="${n===filter}">${n}</button>`).join('')}</div>
 <div class="pick gallery">${list.map(p=>`<button data-open="${p.id}"><div>${photo(p.frames.at(-1)[0])}<span class="tag l">${p.place}</span><span class="tag r">${p.frames.length} images</span></div><strong>${p.title}<i>↗</i></strong><small>${p.ref}  / ${p.mode==='wipe'?'Wipe':p.mode==='row'?'Side by side':'Enlarge'}</small></button>`).join('')}</div></section>`
}
function side(slug){
 return `<aside aria-label="Chapter navigation"><a class="menuTop" href="#contents">All chapters <b>↗</b></a>
   ${chapters.map(([k,t],i)=>`<a ${slug===k?'aria-current="page"':''} href="#${k}"><small>${pad(i+1)}</small> ${t}</a>`).join('')}
   <a class="rule" href="#readme">Instructions</a><a href="#notice">Credits and plates</a>
 </aside>`
}
function article(slug){
 const [name,body]=slug==='license'?['MIT License','<pre class="copyright">'+esc(book.license)+'</pre><p>This license covers the original guide, general-purpose scripts and practice images. For case images see <a href="#notice">separate credits and display terms</a>.</p>']:docs[slug]
 const idx=indexOf(slug), tail=idx>=0?chapters[idx+1]:null, prior=idx>0?chapters[idx-1]:null
 return `<section class="bound read">${side(slug)}
  <article class="prose"><div class="index"><i></i>${idx<0?'APPENDIX / '+label(slug):'CHAPTER '+pad(idx+1)+'  / '+label(slug)}</div>
  <h1>${name}</h1><div class="pageTools"><button data-backtop>Back to top ↑</button><a href="#contents">All chapters ↗</a></div>
  <div id="insert"></div><div id="lesson">${body}</div>
  <div class="pager"><a href="#${prior?.[0]||'contents'}">← ${prior?.[1]||'Contents'}</a><a href="#${tail?.[0]||'home'}">${tail?.[1]||'Home'} →</a></div>
  </article><div id="toc"></div></section>`
}
function nav(){
 const items=A('article h2')
 if(!items.length)return
 Q('#toc').innerHTML='<h3>In this chapter</h3>'+items.map((e,i)=>`<a href="#${page}/${i+1}" data-toc="${i}">${esc(e.textContent)}</a>`).join('')+'<button data-backtop>Back to top ↑</button>'
}
function figureText(){
 A('.examples').forEach(el=>el.innerHTML=examples(el.dataset.plate))
 A('pre:not(.copyright)').forEach(el=>{
   const b=document.createElement('button')
   b.className='copy';b.textContent='Copy';b.dataset.copy='1'
   el.appendChild(b)
 })
}
async function copyCode(b){
 const c=b.closest('pre').querySelector('code')
 try{await navigator.clipboard.writeText(c.innerText);say('Command copied')}
 catch{
  const r=document.createRange();r.selectNodeContents(c)
  const s=window.getSelection();s.removeAllRanges();s.addRange(r)
  say('Selected. Use your system copy shortcut')
 }
}
function sourceLink(path,txt){
 const src=book.inline?'data:text/plain;charset=utf-8,'+encodeURIComponent(path==='LICENSE'?book.license:book.files[path]):path
 return `<a class="download" download="${path.split('/').pop()}" href="${src}">${txt} ↓</a>`
}
function tools(){
 const rows=[
  ["evidence.py","Onboard frame selection and pixel budget","capture"],["fit_grid.py","Planar registration and residuals","registration"],
  ["solve_camera.py","Single-frame camera pose","pose"],["circuit.py","Cross sections and kerb geometry","workshop"],
  ["corner_lab.py","Build a Blender practice scene","workshop"],["road_check.py","Bright flecks on asphalt","asphalt"],
  ["review_board.py","Offline comparison board","review"],["audit_scene.py","Check a reopened scene","audit"]]
 return `<section class="bound minor">${lead('FIELD KIT / 08','Tools and templates','Run all tools locally. Keep the scripts together in one scripts folder and follow the instructions in each chapter. Use a new output folder for each exercise.')}
  <div class="actions"><a class="go" href="#readme">Setup and dependencies →</a><a href="#skill">Skill instructions ↗</a></div>
  <h2>Reshoot checklist</h2>${shotList()}
  <h2>Does the photo have enough detail?</h2>${budgetTool()}
  <h2>Compare two sawtooth kerbs</h2>${teethTool()}
  <h2>Does the kerb cross the line?</h2>${sectionTool()}
  <h2>Download scripts</h2>
  <p class="note">Tools © Tailai Lihe. Retain the <a href="#license">MIT license</a> (${sourceLink("LICENSE","Download full license")}) when redistributing. Place circuit.py alongside corner_lab.py. The default road_check.py example uses images from the extracted package. You can also specify your own pair.</p>
  <div class="filelist">${rows.map(([file,t,k])=>`<div>${sourceLink('scripts/'+file,file)}<span>${t}</span><a href="#${k}">Instructions ↗</a></div>`).join('')}</div>
  <h2>Evidence and review sheets</h2>
  <div class="filelist">${[['shots','Reshoot checklist','capture'],['sources','Sources and permitted use','route'],['stations','Stations and evidence','capture'],['sections_by_id','Join sections by point ID','registration'],['issues','Issues and retests','review'],['renders','Render settings','cycles'],['review','Lap review','review']].map(([s,t,k])=>`<div>${sourceLink('assets/templates/'+s+'.csv',s+'.csv')}<span>${t}</span><a href="#${k}">Instructions ↗</a></div>`).join('')}</div></section>`
}

function budgetTool(){
 return `<section class="instrument calc" aria-label="Photo pixel budget">
 <div class="calcap"><b>Object pixel budget</b><span>One object / pixels</span></div>
 ${measureBox()}
 <div class="fields">${[['Source width',1317],['Source height',256],['Target width',1920],['Target height',360],['Margin',1.25]].map(([k,v],i)=>`<label>${k}<input type="number" value="${v}" min="1" max="${i===4?10:100000}" step="${i===4?.01:1}" inputmode="${i===4?'decimal':'numeric'}"></label>`).join('')}</div>
 <output aria-live="polite"></output><div class="bars"><i></i><i></i></div>
 <small>Measure only the object in the source. Check the limiting dimension, then look at the original edges for defocus or compression.</small></section>`
}
function teethTool(){
 return `<section class="instrument toothlab" aria-label="Sawtooth profile lab">
 <div class="calcap"><b>Longitudinal profile</b><span>Three blocks / exaggerated height</span></div>
 <div class="toothfields">
  <label>Teeth per block<select><option value="1">1 tooth</option><option value="3">3 teeth</option><option value="5">5 teeth</option></select></label>
  <label>Block length <b></b><input aria-label="Paint block length in millimeters" type="range" min="500" max="1800" step="10" value="790"></label>
  <label>Tooth height <b></b><input aria-label="Peak-to-valley height in millimeters" type="range" min="5" max="90" step="1" value="58"></label>
  <label>Rise fraction <b></b><input aria-label="Rising slope percentage" type="range" min="5" max="75" step="1" value="12"></label>
 </div>
 <svg role="img" aria-label="A short rise and long fall in the direction of travel" viewBox="0 0 840 152"></svg>
 <output aria-live="polite"></output><small>Measure pitch along the road. Model the raised ridge across it separately. This diagram shows the middle section only, excluding crossfall, end transitions and tapers.</small></section>`
}
function runWidgets(){
 A('.calc').forEach(el=>{
  const update=()=>{
   const ins=A('.fields input',el), [x,y,u,v,m]=ins.map(e=>Number(e.value)), r=Q('output',el), bars=A('.bars i',el)
   if(ins.some(e=>!e.value||!e.validity.valid)){r.textContent='Enter positive whole pixels and a margin between 1 and 10.';bars.forEach(i=>i.style.width='0');return}
   const f=Math.max(u/x,v/y), pct=Math.round(m*100)
   const needU=Math.ceil(u*pct/100), needV=Math.ceil(v*pct/100)
   r.innerHTML=`<span>Peak enlargement <b>${f.toFixed(2)}×</b></span><span>Suggested minimum <b>${needU} × ${needV}</b></span><strong>${f>1?'Shoot closer':(needU>x||needV>y)?'Low margin':'Enough pixels'}</strong>`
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
   Q('output',el).innerHTML=`<span>Pitch <b>${+(len/n).toFixed(1)} mm</b></span><span>Rise length <b>${+(len*p/(n*100)).toFixed(1)} mm</b></span><span>Three blocks <b>${n*3} teeth</b></span>`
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
 Q('#lighttitle').innerHTML=`<span>${p?esc(p.place)+' / '+esc(p.ref):type(selected)}</span><strong>${esc(p?p.title:images[selected][3])}</strong>`
 const split= lightMode==='wipe'
 const note=p?.hint||images[selected][3]
 const link=p?`<a href="#${p.page}">Read chapter →</a>`:''
 const tab=(k,t)=>`<button data-pick="${k}" aria-pressed="${lightMode===String(k)}">${t}</button>`
 frame.innerHTML=`<div class="lightacts"><div>
 ${p?.mode==='wipe'?tab('wipe','Wipe'):''}${data.length>1?tab('pairs','Side by side'):''}${data.map((e,i)=>tab(i,e[1])).join('')}</div>
 <div>${!split&&lightMode!=='pairs'?'<button data-zoom="1">Fit</button><button data-zoom="2">2×</button><button data-zoom="4">4×</button><button data-zoom="0" title="One source pixel per CSS pixel">Actual size</button>':''}
 ${p?'<button aria-label="Previous set" data-group="-1">←</button><button aria-label="Next set" data-group="1">→</button>':''}</div></div>
 <div class="lightstage mode-${lightMode}">
 ${split?wipe(p,50):lightMode==='pairs'?data.map(([key,n])=>`<button class="cell" data-cell="${key}">${photo(key,'',true)}<span>${n}</span></button>`).join(''):photo(selected,'solo',true)}
 </div>
 <div class="lightnote"><span>${esc(note)}</span>${link}</div>
 <div class="footnote"><a href="#notice">${credit(selected)}</a><span>${lightMode==='pairs'?data.length>2?'Select to enlarge · Scroll on narrow screens to see all':'Select an image to enlarge':split?'Drag the divider or use arrow keys':'Zoom, then drag or scroll to inspect details'}</span></div>`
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
  list.push(`<a href="#${slug}"><b>${esc(label(slug))} ↗</b><small>${from?'…':''}${esc(v.slice(from,from+104))}</small></a>`)
 }
 Q('#results').innerHTML=list.join('')||'<p>No results. Try “grass”, “texture” or a turn number.</p>'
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
  <div class="calcap"><b>Select the shots you still need</b><span>Choose only gaps in the evidence</span></div>
  <div class="boxbuttons"><button data-essential>Four priorities</button><button data-clear>Clear</button><button data-share>Copy request</button><strong aria-live="polite"></strong></div>
  <div class="asks">${book.shots.map(q=>`<label><input type="checkbox" value="${esc(q.id)}" ${q.priority==='First'?'checked':''}><span><b>${esc(q.subject)}</b><small>${esc(q.views)}</small></span></label>`).join('')}</div>
  <div class="shotdesk"><label>Turn number and location <input type="text" maxlength="100" placeholder="For example, T5 exit on the right before the bridge"></label><button data-show>Preview text</button><button data-print>Print selection</button></div>
  <textarea readonly aria-label="Reshoot request preview" hidden rows="7"></textarea>
  <small>Selections last only on this page. Copy or print before leaving. No message is sent.</small>
 </section>`
}
function setupShots(el){
 const picks=A('[type=checkbox]',el), place=Q('[type=text]',el), output=Q('textarea',el)
 const make=()=>{
  const list=picks.flatMap((opt,i)=>opt.checked?[book.shots[i]]:[])
  Q('strong',el).textContent=`Selected ${list.length} / ${picks.length} items`
  output.value=(place.value.trim()?place.value.trim()+' · ':'')+'Circuit reshoot list\n'+
      (list.length?list.map((s,i)=>`${i+1}. ${s.subject} · ${s.views} Check ${s.decision[0].toLowerCase()+s.decision.slice(1)}.`).join('\n')+
      '\nPlease share existing originals at full resolution first. Include the date, layout and driving direction. Take extra photos only in approved stationary areas. Thank you!':'No items selected.')
  Q('[data-share]',el).disabled=Q('[data-print]',el).disabled=!list.length
 }
 el.oninput=make
 Q('[data-essential]',el).onclick=()=>{picks.forEach((v,i)=>v.checked=book.shots[i].priority==='First');make()}
 Q('[data-clear]',el).onclick=()=>{picks.forEach(v=>v.checked=false);make()}
 Q('[data-show]',el).onclick=ev=>{output.hidden=!output.hidden;ev.currentTarget.textContent=output.hidden?'Preview text':'Hide preview'}
 Q('[data-share]',el).onclick=async()=>{
  try{await navigator.clipboard.writeText(output.value);say('Reshoot list copied')}
  catch{output.hidden=false;Q('[data-show]',el).textContent='Hide preview';output.select();say('Text selected. Use your system copy shortcut')}
 }
 Q('[data-print]',el).onclick=()=>{
  Q('#sheet')?.remove()
  const part=document.createElement('section')
  part.id='sheet'
  const printed=document.createElement('p')
  printed.textContent=output.value
  part.append(printed)
  part.append('© 2026 Tailai Lihe / Circuit modeling in Blender · Reshoot log')
  document.body.append(part)
  const reset=()=>{part.remove();window.removeEventListener('afterprint',reset)}
  window.addEventListener('afterprint',reset)
  try{window.print()}catch{reset();say('Copy the list and print from your system')}
 }
 make()
}
function measureBox(){
 return `<div class="measure">
  <div class="boxbuttons"><button data-cone>Measure the onboard cone</button>
  <button data-upload>Choose local photo</button><button data-clearphoto hidden>Remove photo</button>
  <input type="file" accept="image/jpeg,image/png,image/webp" aria-label="Choose a photo" hidden></div>
  <small>JPEG, PNG and WebP supported. Photos stay in this page. Nothing is uploaded or saved to the handbook.</small>
  <div class="roiInfo" role="status"></div>
  <div class="roimap" hidden><img alt="Select the area to measure" draggable="false"><div></div></div>
  <small class="roihint" hidden>Drag between opposite corners or enter dimensions below. The preview rounds to whole pixels.</small>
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
  info.textContent=`${a} × ${b} px / x ${x} y ${y} / Selection ${w} × ${h} px`
  layer.style.cssText=`left:${100*x/a}%;top:${100*y/b}%;width:${100*w/a}%;height:${100*h/b}%`
  layer.hidden=false;update()
 }
 async function load(localFile){
  reset()
  const turn=token
  if(localFile&&(!['image/jpeg','image/png','image/webp'].includes(localFile.type)||localFile.size>40*1024*1024)){
   info.textContent='Use a JPEG, PNG or WebP up to 40 MiB.';return
  }
  const im=Q('img',dest)
  try{
   info.textContent='Reading pixels…'
   im.src=localFile?(url=URL.createObjectURL(localFile)):images['cones-ref'][0]
   await im.decode()
   if(turn!==token)return
   if(!im.naturalWidth||im.naturalWidth>100000||im.naturalHeight>100000)throw Error()
   preview=im
   dest.hidden=clear.hidden=hint.hidden=false
   hint.textContent=(localFile?'':'Sonoma T11 onboard © Tailai Lihe. For display with this guide only.')+'Drag a new selection or enter dimensions manually. The preview rounds to whole pixels.'
   if(!localFile&&im.naturalWidth===1440&&im.naturalHeight===810){
    fields[2].value=72;fields[3].value=96;fields[4].value=1.25
    select(458,485,52,71)
   }else select(0,0,im.naturalWidth,im.naturalHeight)
  }catch{
   if(turn===token){reset();info.textContent='Cannot read this image. Try a standard 8-bit still.'}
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
   info.textContent='Using manual dimensions. Draw a new selection to sync them.'
  }
 }
}

function sectionTool(){
 return `<section class="instrument crosslab" aria-label="Kerb section relative to the road edge">
  <div class="calcap"><b>Zero at the right edge</b><span>Sonoma T5 / mm</span></div>
  <div class="boxbuttons"><button type="button" data-profile="fixed">Revised section</button>
  <button type="button" data-profile="fault">Simulate intrusion</button></div>
  <svg viewBox="0 0 780 255" role="img" aria-label="From track to grass, with exaggerated height and positive offsets to the right"></svg>
  <div class="crossfields">
   <label>Line inset <b></b><input type="range" min="0" max="160" value="85" aria-label="White line inset in millimeters"></label>
   <label>Ramp offset <b></b><input type="range" min="-300" max="80" value="9" aria-label="Ramp start relative to the road edge in millimeters"></label>
   <label>Peak height <b></b><input type="range" min="0" max="140" value="100" aria-label="Peak above the edge in millimeters"></label>
  </div>
  <output aria-live="polite"></output>
  <small>The kerb is 1160 mm wide and the white line is 130 mm wide. Positive offsets point toward the grass. A negative gap means overlap. Height is measured above the road edge at this station and exaggerated about 3×. The intrusion example illustrates the sign convention only. The practice script rejects negative offsets.</small>
  <div class="bendexport"><a data-bend download="guide-bend.json">Download exercise settings ↓</a><small data-expnote></small></div>
  <details class="bendrun"><summary>Build these two kerbs in Blender</summary><small>Place guide-bend.json at the root of your skill practice copy. Run the commands in order to generate a fictional bend from scratch. Count the teeth and inspect the right yellow kerb. Use a new output directory.</small><pre><code></code><button class="copy" data-copy="1">Copy</button></pre><small>For exercise setup and executable paths, see <a href="#workshop">Chapter 05</a>. Dimensions are rounded along the arc. Check the report for actual pitch.</small></details>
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
  <text x="180" y="20" text-anchor="middle">Edge 0</text>
  <text x="16" y="120">White line</text><text x="16" y="150" font-size="16">${fmt(-i-130)} to ${fmt(-i)}</text>
  <text x="187" y="67">Ramp ${fmt(g)}</text>
  <text x="${peak+11}" y="${h>50?Y(1)+42:145}">${h} mm</text>
  <text x="16" y="249">← Track</text><text x="763" y="249" text-anchor="end">Grass →</text></g>`
  graph.innerHTML=fsvg
  const gap=g+i, cross=Math.max(0,-g)
  answer.innerHTML=`<span>Line to ramp <b>${fmt(gap)} mm</b></span><span>Overlap <b>${cross} mm</b></span><strong>${g<0?gap<0?'Beyond white line':'On the asphalt':g===0?'At the edge':'Starts on grass'}</strong>`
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
  note.textContent=g<0?'The ramp starts inside the track. Move it back to the edge or grass before downloading.':'Raise the peak to make the ridge visible.'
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
 note.textContent='Fictional right turn · '+n+(n===1?' tooth':' teeth')+' per block, yellow kerb peak '+h+' mm. Only these two sets of practice settings are exported.'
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
  after:'#asphalt-s2', title:'Four paths through the asphalt shader', dest:'Material · Laguna Seca',
  paths:[
   ['Base color','c','Image Texture|Base map · sRGB|Color','RGB to BW|Map Range and ramp|Color Ramp color','Principled BSDF|Base Color|Metallic 0','Disconnect rubber and wear first. Remap luminance from 0.021–0.115 before applying color. Keep the white line separate.','Lower the bright end of the ramp. The aggregate should retain contrast with fewer bright flecks.'],
   ['Highlights','v','Image Texture|Roughness · Non-Color|Color','Map Range|0.35–0.944|0.732–0.879','Principled BSDF|Roughness|Clamp to 0–1','Use Math nodes to add patch and tire masks after remapping, then clamp.','Lock base color and toggle just the −0.015 adjustment for wheel tracks. The reflection band should narrow in raking light.'],
   ['Tangent normal','n','Normal Map|Tangent · chosen UV|Normal','Bump|Normal|Normal','Principled BSDF|Normal|Shading only','Connect the Non-Color normal texture to Color on Normal Map. Feed fine grain height into Height on Bump.','Set Bump Strength to zero to inspect tangent normals. Restore the fine grain and check for sparkle at grazing angles.'],
   ['Fine grain','h','Image Texture|Grayscale · Non-Color|Color','Bump|Height|Normal','Principled BSDF|Normal|Kerb mesh unchanged','Feed tangent normal and height into the same Bump. Try Distance 0.000617 in a metric scene. Raise Strength gradually.','Rotate the side light and check for inverted grain shading. Model height in the mesh wherever it affects the silhouette or tires.']
  ]
 },
 vehicle:{
  after:'#vehicle-s5',title:'Separate silver base and clear coat',dest:'Material · 159 GR Supra',
  paths:[
   ['Silver A','h','Voronoi Texture|3D · F1 · 951|Color','Bump|Height · 89 µm|Normal','Principled A|Normal|Flake reflection','Use Bump Distance 0.000089 m and Strength 0.047. Connect Normal to the silver base. Keep the coat normal separate.','Set the final Mix Shader factor to 0 to isolate the narrower silver highlight.'],
   ['Silver B','h','Noise Texture|3D · Scale 191|Fac','Bump|Height · 105 µm|Normal','Principled B|Normal|Flake reflection','Use Noise Detail 2.5, Roughness 0.589, Bump Distance 0.000105 m and Strength 0.021.','Set the final Mix Shader factor to 1. The silver reflection should be wider than A while reflected window frames stay crisp in the coat.'],
   ['Clear coat','n','Geometry|Smooth surface|Normal','Bump × 3|Coarse → mid → fine|Normal','Principled A / B|Coat Normal|One shared chain','Connect each Normal output to the next Normal input. Connect each Noise Fac to its own Height and route the final normal to both Coat Normal sockets.','Temporarily connect Geometry Normal directly to both Coat Normal sockets. Once the long highlight straightens, restore one stage at a time.'],
   ['Combine','s','Principled A / B|Separate coats|Two BSDFs','Mix Shader|A then B|Fac 0.515','Material Output|Surface|One surface','Combine the shaders with Mix Shader. Set both Coat Weight values to 0.91.','Use a long reflection from a side barrier. If breaks stay pinned to panel seams, check normals and topology.']
  ]
 },
 landscape:{
  after:'#landscape-s3',title:'Backlighting grass blades',dest:'Material · Sonoma',
  paths:[
   ['Diffuse direction','n','Geometry|World space|Normal','Mix · Vector|Blend toward world up|Normalize','Principled BSDF|Normal|Reflection only','Feed the normal into A and set B to (0, 0, 1). This case used a factor of 0.715 followed by Vector Math set to Normalize.','Set the factor to 0 and check for more dark dots. If the whole slope glows uniformly, inspect blade emission and the ground layer.'],
   ['Transmission','s','Blade base color|Keep tip variation|Color','Translucent BSDF|Color|BSDF','Mix Shader|Second shader|Keep blade normals','Use the default Translucent normal or the original blade normal. Only the Principled branch gets the upward blend.','Compare the same tuft in front and back light. Backlit blades should transmit pale color while shadows remain near the roots.'],
   ['Combine','s','Two BSDFs|Reflection then transmission|Shader','Mix Shader|Fac 0.266|Shader','Material Output|Surface|Emission off initially','Keep the same tuft, seed and lighting. Compare 0 and 0.266. The case setting applies to that lighting only.','Count bright and dark specks in a full-size frame. Check for dark flicker in a moving view.']
  ]
 },
 air:{
  after:'#air-s1',title:'Sky and fill in the World shader',dest:'World · Thunderhill',
  paths:[
   ['Sample direction','n','Texture Coordinate|World shader|Generated','Vector Rotate|Rotate about Z|Vector','Environment Texture|Vector|HDR environment','Use the World sampling direction. This example rotates 0.71 rad about Z. Lighting and the visible sky share that direction.','Check the sun and shadows with a mirror ball and vertical pole. Sampling rotation and solar azimuth are separate angles.'],
   ['Environment fill','c','Environment|Linear HDR|Color','Vector Math|Minimum then Multiply|Linear color','Mix · Color|A|Base environment','Take the per-channel Minimum with (6, 6, 6), then multiply by (1.008, 0.983, 0.964). Feed the cloudy sky into B.','Disable the extra Sun temporarily. If a hard second shadow remains, inspect the direct highlight in the environment map.'],
   ['Ray weights','v','Light Path|Camera and glossy|Two flags','Math|Weight glossy then Add|Clamp','Mix · Color|Factor|0 for A, 1 for B','Add Is Camera Ray to 0.416 times Is Glossy Ray and clamp to 0–1.','Full cloud shapes should appear in the onboard view. Reduce the glossy weight while watching the paint and leave the sun fixed.'],
   ['Output','w','Mix · Color|A fill, B sky|Result','Background|Color|Strength 0.948','World Output|Surface|World output','Connect the branches above to a single sky output. The separate Sun is a light object in the scene.','Check pole shadows, sky and glass reflections together. Add haze after the directions agree.']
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
  <div class="wirectrl" role="group" aria-label="Choose a shader branch">${spec.paths.map(([txt],i)=>`<button data-wire="${i}" type="button" aria-controls="${label}">${esc(txt)}</button>`).join('')}</div>
  <div id="${label}" aria-live="polite" aria-atomic="true" class="wireview"></div>`
 target.after(el)
 const draw=(i)=>{
  const [txt,kind,a,b,c,link,test]=spec.paths[i]
  const group=Q('.wireview',el)
  const connector=`<svg aria-hidden="true" viewBox="0 0 40 18" width="40" height="18"><path d="M0 9H37M29 3L37 9 29 15" stroke="currentColor" stroke-width="2" fill="none"/></svg>`
  group.innerHTML=`<div class="wirechain t-${kind}" role="list" aria-label="${esc(txt)}, in signal order">
   ${[a,b,c].map(node=>{
    const [name,detail,pin]=node.split('|')
    return `<div class="wirenode" role="listitem"><div><b>${esc(name)}</b></div><span>${esc(detail)}</span><em>${esc(pin)}</em></div>`
   }).join(connector)}
  </div>
  <div class="testwire"><div><b>Connect</b><span>${esc(link)}</span></div>
  <div><b>Test render</b><span>${esc(test)}</span></div></div>`
  for(const b of A('[data-wire]',el))b.setAttribute('aria-pressed',String(+b.dataset.wire===i))
 }
 for(const b of A('[data-wire]',el))b.onclick=()=>draw(+b.dataset.wire)
 draw(0)
}

loadPage()
