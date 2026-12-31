'use strict';
const $=s=>document.querySelector(s), all=s=>[...document.querySelectorAll(s)];
const {shots,signals,plan,media,clips}=JSON.parse($('#data').textContent);
const file=s=>media[s]||s;
const num=(n,l=2)=>String(n).padStart(l,'0');
const fid=n=>'F'+num(n,4), src=n=>file('assets/stills/f'+num(n,4)+'.jpg');
const timer=x=>num(Math.floor(x/60))+':'+(x%60).toFixed(3).padStart(6,'0');
const modeLabel={track:"Level chase",mount:"Body mount",flight:"High chase",top:"Overhead",pass:"Trackside pan"};
const pictures=shots.flatMap(s=>s.stills);
const snap=(el,press)=>el.setAttribute('aria-pressed',String(press));
function listen(node,fn){node.addEventListener('click',ev=>{let button=ev.target.closest('button');if(button && node.contains(button))fn(button)})}
function showBig(pic,txt){$('#big').src=pic.src;$('#big').alt=txt;$('#alttext').textContent=txt;$('#modal').showModal()}
all('dialog').forEach(m=>m.addEventListener('click',e=>{if(e.target===m)m.close()}));
all('.chapters img').forEach(img=>{
 img.tabIndex=0;img.role='button';img.title='Enlarge';img.onclick=()=>showBig(img,img.alt);
 img.onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();img.click()}};
});
let visible=1808;
const rail=$('#rail');
shots.forEach((s,i)=>{
 let btn=document.createElement('button'),represent=s.stills.length===3?s.stills[1]:s.stills[0];
 btn.className='thumb';btn.dataset.f=represent;btn.title=s.turn+' · '+s.title;
 btn.setAttribute('aria-label',num(i+1)+' '+btn.title);
 btn.innerHTML='<img alt=""><span></span>';
 btn.querySelector('img').src=src(represent);
 btn.querySelector('span').textContent=num(i+1)+'  '+s.turn;
 rail.append(btn);
 let tick=document.createElement('button');tick.className='tick'+(s.stills.length>1||i===25?' feature':'');
 tick.style.flexGrow=s.out-s.in+1;tick.dataset.f=represent;
 tick.title=num(i+1)+' '+s.title+'  '+timer(s.start_s);
 tick.setAttribute('aria-label',tick.title);$('#ticks').append(tick);
});
function exhibit(f){
 let i=shots.findIndex(o=>o.stills.includes(f));if(i===-1)return;
 const s=shots[i],write=(id,t)=>$(id).textContent=t;
 visible=f;$('#frame').src=src(f);
 $('#frame').alt=[s.turn,s.title,fid(f),s.mm+' mm'].join(' · ');
 write('#clock',timer((f-1)/24));write('#flabel',fid(f));
 write('#cut','CUT '+num(i+1)+' / 33');
 write('#shotTitle',s.title);write('#shotMode',s.turn+'  /  '+modeLabel[s.mode]+' · '+s.mode.toUpperCase());
 write('#mm',s.mm+' mm');write('#iris','f/'+s.fstop.toFixed(1));write('#ms',(1000*s.shutter/24).toFixed(2)+' ms');
 $('#shuter').title=s.shutter+' frame × 1000 / 24';
 write('#why',s.why);write('#how',s.how);write('#count',num(pictures.indexOf(f)+1)+' / 37');
 write('#interval',fid(s.in)+' – '+fid(s.out)+'   ·   '+(s.out-s.in+1)+' frames   ·   '+s.shutter+'-frame shutter');
 $('#recipe').href=[14,15,16].includes(i+1)?'#t6':[18,19].includes(i+1)?'#t7':[25,26,27].includes(i+1)?'#t10':([4,8].includes(i+1)?'#angles':'#modes');
 $('#recipe').textContent=$('#recipe').hash==='#modes'?'Camera coordinates ↘':'Read the breakdown ↘';
 $('#pick').value=i;
 $('#samples').replaceChildren();
 if(s.stills.length>1)for(let n of s.stills){
  let el=document.createElement('button');el.textContent=fid(n);el.dataset.f=n;snap(el,n===f);$('#samples').append(el)
 }
 all('#quick button').forEach(el=>snap(el,s.stills.includes(+el.dataset.f)));
 all('.thumb').forEach((btn,j)=>snap(btn,j===i));
 all('.tick').forEach((btn,j)=>snap(btn,j===i));
 const thumb=rail.children[i];
 rail.scrollLeft+=thumb.getBoundingClientRect().left-rail.getBoundingClientRect().left-(rail.clientWidth-thumb.offsetWidth)/2;
}
function relative(d){exhibit(pictures[(pictures.indexOf(visible)+pictures.length+d)%pictures.length])}
['#quick','#rail','#ticks','#samples'].forEach(k=>listen($(k),b=>exhibit(+b.dataset.f)));
$('#pick').onchange=e=>exhibit(+rail.children[+e.target.value].dataset.f);
$('#prev').onclick=()=>relative(-1);$('#next').onclick=()=>relative(1);
$('#still').onclick=()=>showBig($('#frame'),$('#frame').alt+'　'+$('#why').textContent);
exhibit(1808);

let groundCar=(x,y,scale,angle=0)=>'<g transform="translate('+x+' '+y+') rotate('+angle+') scale('+scale+')">'+
'<g fill="#0b1112" stroke="#91a09d" stroke-width="1"><rect x="-72" y="-44" width="34" height="12" rx="3"/><rect x="-72" y="32" width="34" height="12" rx="3"/><rect x="39" y="-44" width="34" height="12" rx="3"/><rect x="39" y="32" width="34" height="12" rx="3"/></g>'+
'<path fill="#aeb8b6" d="M-87-37 H64 Q89-37 89-20 V20 Q89 37 64 37 H-87 Q-94 32-94 0 T-87-37"/><path fill="#516362" d="M-58-26 L25-30 44-20 44 20 25 30-58 26Z"/><rect x="-34" y="-24" width="49" height="48" rx="3" fill="#cfd7d2"/><path stroke="#1e2d2c" stroke-width="5" d="M-86-42v84"/><path stroke="#e27f57" stroke-width="5" d="M-94-30v14m0 32v14"/></g>';
const svgBase='<svg viewBox="0 0 600 301" role="img" aria-label="Relative camera positions in plan view, diagram only" xmlns="http://www.w3.org/2000/svg"><defs><pattern id="grid" width="24" height="24" patternUnits="userSpaceOnUse"><path d="M24 0H0V24" stroke="#21302f" stroke-width="1" fill="none"/></pattern><marker id="head" markerWidth="6" markerHeight="6" refX="4" refY="3" orient="auto"><path d="M0 0 5 3 0 6" fill="#a8efd0"/></marker></defs><rect x="0" y="14" width="600" height="270" fill="url(#grid)" opacity=".7"/>';
const mark=(x,y,color,label,dx,dy,draw)=>'<g transform="translate('+x+' '+y+')" fill="'+color+'">'+draw+'<text x="'+dx+'" y="'+dy+'" font-size="17" font-family="system-ui">'+label+'</text></g>';
const cam=(x,y,txt='Eye',dx=15,dy=6)=>mark(x,y,'#abe9c9',txt,dx,dy,'<circle r="7"/><circle r="13" fill="none" stroke="#abe9c9" stroke-width="1.5"/>');
const aim=(x,y,txt='Aim',dx=14,dy=4)=>mark(x,y,'#ffb474',txt,dx,dy,'<circle r="8" fill="#101314"/><path d="M-10 0h20 M0 -10v20" stroke="#ffb474" stroke-width="3"/>');
const arr=(d,arrow=true)=>'<path d="'+d+'" stroke="#a8efd0" stroke-width="1.8" stroke-dasharray="6 5" fill="none" '+(arrow?'marker-end="url(#head)"':'')+'/>';
const fill=d=>'<path d="'+d+'" fill="#96eaca" fill-opacity=".16" stroke="#648781" stroke-width="1.3"/>';
const textAt=(x,y,txt)=>'<text x="'+x+'" y="'+y+'" fill="#d8e5e2" font-size="16" font-family="system-ui">'+txt+'</text>';
const lane='<path stroke="#536160" stroke-width="2" d="M20 48 H580 M20 210 H580"/><path stroke="#62706b" stroke-dasharray="35 18" d="M20 128 H580"/>';
const forward=arr("M460 117h93")+textAt(464,103,'Travel');
const diagrams={
 mount:[1024,'MOUNT  /  24 mm','Keep the fender in frame','Mount on the sprung body behind the right front wheel. The wheel steers independently while the camera inherits body and suspension motion.','Eye (0.32, −1.36, 0.57) m · Aim (1.40, −0.91, 0.33) m',
  groundCar(258,124,1.78)+forward+fill('M282 229 L396 104 L456 265Z')+arr('M282 229L365 194',false)+cam(282,229,'Eye',-56,10)+aim(365,194,'Front right',62,19)+textAt(68,47,'+Y Left')+textAt(68,222,'−Y Right')],
 track:[535,'TRACK  /  53 mm','Give nose dive a reference','Descend behind the car, aiming at mid-body. Follow horizontal heading with the road and tail lamps in frame. The horizon stays stable as the nose dips.','Behind 11.4 → 8.0 m · Height 3.0 → 1.16 m',
  lane+fill('M120 154 L382 72 L392 182Z')+groundCar(358,132,.8)+arr('M120 154L355 132',false)+cam(120,154)+aim(358,132,'',0,0)+forward+arr('M95 245h130')+textAt(248,250,'Parallel travel')],
 pass:[230,'PASS  /  77 mm','Let the car pass a fixed rail','Freeze the coordinate frame as the car passes. The camera moves only on this rail and aims at the car. Use identical eye endpoints for a fixed pan.','Anchor 9.54 s · Lateral offset about 18–19 m',
  lane+groundCar(316,108,.62)+forward+fill('M265 246 L208 78 L430 123Z')+arr('M265 246 L322 109',false)+arr('M124 246 H455')+cam(265,246,'Rail',-40,32)+aim(322,109,'',0,0)+textAt(76,105,'Pass')],
 flight:[985,'FLIGHT  /  37 mm','Carry the chase through the turn','Connect start, middle and end with one curve. Cover the middle with a close-up. On return, the camera has moved closer to the tail centerline. Positions are relative to travel.','F0972 → F1079 · Height 6.38 → 6.50 → 4.10 m',
  groundCar(421,72,.83)+arr('M495 72h53')+fill('M136 244 L376 38 L486 111Z')+arr('M136 244L418 72',false)+arr('M136 244Q166 172 108 125')+cam(136,244,'Start',15,16)+cam(143,179,'Mid',17,5)+cam(108,125,'End',-55,-16)+aim(421,72,'',0,0)+textAt(325,227,'41-frame insert')+textAt(325,255,'F0998 – F1038')],
 top:[1201,'TOP  /  25 mm','Hold the frame as the car turns','Aim straight down with a fixed world direction at screen top. Let the car enter at lower right and turn into the upper half. The optical center projects to the middle.','50.000 s · Width 248.2 m · Height 124.1 m',
  '<rect x="52" y="27" width="496" height="248" fill="#1a2929" stroke="#759892"/><path d="M548 205H180 Q115 205 117 127 Q120 57 198 74 L548 135" stroke="#4c5b5b" stroke-width="42" fill="none"/>'+groundCar(430,206,.21,180)+cam(300,151,'Axis ⊗',17,5)+aim(430,206,'Car',16,6)+arr('M300 136 V52')+textAt(316,62,'Up')+textAt(65,261,'Active 2∶1')]
};
function diagram(mode){
 const [f,tag,title,copy,note,draw]=diagrams[mode];$('#diagramTitle').textContent=tag;$('#refFrame').textContent=fid(f);
 $('#diagramText').innerHTML='<h3>'+title+'</h3><p>'+copy+'</p>';$('#diagramNote').textContent=note;
 $('#plot').innerHTML=svgBase+draw+'</svg>';$('#showAngle').onclick=()=>exhibit(f);
 $('.legend').innerHTML=mode==='top'?'<span>● Axis</span><span>✚ Car</span><span>Framing diagram</span>':'<span>● Eye</span><span>✚ Target</span><span>Top view · Nose right</span>';
 all('#diagramTabs button').forEach(b=>snap(b,b.dataset.mode===mode))
}
listen($('#diagramTabs'),b=>diagram(b.dataset.mode));diagram('mount');
function steps(selector,initial,fn){
 let buttons=all(selector+' button');
 function apply(i){buttons.forEach((b,j)=>snap(b,i===j));fn(i)}
 listen($(selector),b=>apply(+b.dataset.i));apply(initial);
}
const controlAtFrame=f=>signals[Math.min(signals.length-1,Math.floor((f-1)*50/24+1e-7))];
let lampIndex=1,lampRender=1;
function showLamp(){
 const f=[81,82,118,119][lampIndex],s=controlAtFrame(f);
 const pic=$('#lampFrame'),engine=lampRender?'cycles':'fast';
 const label=fid(f)+'　/　'+((f-1)/24).toFixed(3)+' s　·　'+(s.light?'Lamps on':'Lamps off')+'　·　'+s.brake.toFixed(2)+' bar　·　'+(lampRender?'Cycles':'Workbench');
 pic.src=file('assets/switch/'+engine+'-'+num(f,4)+'.jpg');
 pic.alt=label;$('#lampCap').textContent=label;
}
steps('#lampSteps',1,i=>{lampIndex=i;showLamp()});
steps('#lampRenderer',1,i=>{lampRender=i;showLamp()});
$('#lampPic').onclick=()=>showBig($('#lampFrame'),$('#lampFrame').alt);
steps('#wheelSteps',1,i=>{
 let f=[1009,1024,1036][i];let t=['42.000 s   /   Steering +67.4°   ·   Yaw +31.7°/s','42.625 s   /   Steering near −103.0°   ·   Yaw +9.6°/s','43.125 s   /   Steering about +10°   ·   Recovering'][i];
 $('#wheel').src=src(f);$('#wheelStats').textContent=fid(f)+'   '+t;$('#wheel').alt='Right front · '+t
});
steps('#skySteps',0,i=>{
 let [f,h,x,y]=[[1201,172.35,76.3,72.2],[1268,125.7,49.1,81.2],[1321,80.71,40.5,53.3],[1359,64.32,50.9,31.5]][i];
 $('#sky').src=src(f);$('#dot').style.left=x+'%';$('#dot').style.top=((40+6.4*y)/720*100)+'%';
 $('#skyStats').textContent=fid(f)+'   Height '+h.toFixed(2)+' m   ·   Width '+(h*36/25).toFixed(1)+' m';
 $('#sky').alt='T7 overhead · '+$('#skyStats').textContent
});
const studies=[
 ['onboard-start','Start / Early onboard check','#ch07',[
  [966,479,'Find the right wall base, then the white line','A narrow gap separates the line from the wall. Mark the same edge in the recording and clay at the same image height. Swapping edges creates an apparent position error.'],
  [345,389,'Cross-check the opposite side','Project both boundaries. If they fan out, check lens, crop and road width first. Shifting the whole lap to close the right gap can carry a left-side error into the next turn.'],
  [516,315,'Use the distant tower for heading','When the tower aligns but the foreground misses, check lateral position, wall and camera mount offset. The first-frame camera-to-wall gap changed from 5.618 to 3.015 m in the model. Measure tire clearance separately.']]],
 ['f1808','F1808　/　75.292 s　/　25 mm','#t10',[
  [612,551,'How far onto the kerb?','Keep the contact patch and outer kerb edge visible. The wheel center on the stripe cannot prove full-tread contact. Disable blur, check inner, middle and outer tire samples, then measure the footprint.'],
  [1017,440,'The left rear follows later','Check when the rear tire starts climbing the teeth against its own contact time. For a straight crossing, divide wheelbase by speed for a rough delay. In a corner, inspect the separate wheel paths.'],
  [418,585,'Check the splitter for intersection','Clay can reveal a possible clash. In a side view measure minimum distance from the lower lip to road triangles. Overlapping pixels alone do not warrant scrape audio.']]],
 ['f1881','F1881　/　78.333 s　/　97 mm','#t10',[
  [405,330,'The apex is now on the right','The preceding left-front close-up and the raised apex are on opposite sides. Follow the stripe to the nose and read its heading. The body hides the right tire near the kerb.'],
  [582,419,'You can see the left front','Both axles and body attitude are visible here. Verify right-side lift with a low view from the right or an orthographic section. Overlay both right wheel heights and contact classes.'],
  [859,464,'Let contact type drive sound','Check the light thumps as each axle leaves the crest. Peak 50 ms RMS here was just 7.4% of the entry rumble. A cut to telephoto should preserve trigger time.']]]
];
function focusPin(k){
 all('#pins button,#pinNotes button').forEach(b=>snap(b,+b.dataset.k===k));
 $('#studyConclusion').textContent=studies[+$('#study').dataset.tab][3][k][3]
}
for(const q of ['#pins','#pinNotes'])listen($(q),b=>focusPin(+b.dataset.k));
steps('#studyTabs',1,i=>{
 const [name,desc,dest,points]=studies[i];$('#study').dataset.tab=i;
 $('#studyImage').src=file('assets/stills/'+name+'.jpg');$('#studyImage').alt='Clay check · '+desc;
 $('#studyId').textContent=desc;$('#studyLink').href=dest;
 $('#studyLink').textContent=i?'T10 cameras and sound ↘':'Clay comparison and marking ↘';
 $('#pins').replaceChildren();$('#pinNotes').replaceChildren();
 points.forEach(([x,y,topic],k)=>{
   for(const id of ['#pins','#pinNotes']){
    const b=document.createElement('button');b.dataset.k=k;b.innerHTML='<b>'+(k+1)+'</b>';
    if(id==='#pins'){b.style.left=(x/12.8)+'%';b.style.top=(y/7.2)+'%';b.setAttribute('aria-label',(k+1)+' '+topic)}
    else b.append(document.createTextNode(topic));
    $(id).append(b)
   }
 });
 focusPin(0)
});
$('#studyPic').onclick=()=>showBig($('#studyImage'),$('#studyId').textContent+'　'+$('#studyConclusion').textContent);
function setWipe(v){
 $('#slider').value=v;$('#wipe').style.setProperty('--pos',v+'%');
 $('.wl').hidden=v<27;$('.wr').hidden=v>69;$('.rule').hidden=v===0||v===100;
 all('#wipeSteps button').forEach(b=>snap(b,+b.dataset.p===v))
}
listen($('#wipeSteps'),b=>setWipe(+b.dataset.p));
$('#slider').oninput=e=>setWipe(+e.target.value);
steps('#insertSteps',1,i=>{
 const [fileName,f,label]=[['frame_0143',143,'Last high chase frame'],['frame_0155',155,'Right fender insert'],['hidden_0155',155,'Chase continues behind the cut'],['frame_0167',167,'First frame back']][i];
 $('#insertView').src=file('assets/insert/'+fileName+'.jpg');
 $('#insertCap').textContent=fid(f)+'   /   '+((f-1)/24).toFixed(3)+' s   ·   '+label;
 $('#insertView').alt=$('#insertCap').textContent
});
$('#insertPic').onclick=()=>showBig($('#insertView'),$('#insertCap').textContent);
steps('#lensSteps',0,i=>{
 const files=['45-near','70-near','70-far'];
 $('#optic').src=file('assets/optics/'+files[i]+'.jpg');
 $('#opticCaption').textContent='F0132   /   '+['45 mm · 43.6° horizontal field · Baseline','70 mm · 28.8° horizontal field · 1.56× at the same spot','70 mm · 28.8° horizontal field · Compare perspective after moving back'][i];
 $('#optic').alt=$('#opticCaption').textContent
});
['wheel','sky','optic'].forEach(x=>$('#'+x+'Pic').onclick=()=>showBig($('#'+x),$('#'+x).alt));
const vid=$('#demo');vid.volume=.36;
const plot=key=>signals.map((s,j)=>(j?'L':'M')+(s.t*30).toFixed(1)+' '+(key==='steer'?49-47*s.steer/90:96-92*s.brake/30).toFixed(1)).join(' ');
$('#signal').innerHTML='<path d="M0 2H360M0 49H360M0 96H360" stroke="#3c4947" fill="none"/><path d="'+plot('steer')+'" fill="none" stroke="#aceacb" stroke-width="1.7"/><path d="'+plot('brake')+'" fill="none" stroke="#ffac70" stroke-width="1.7"/><path id="playhead" d="M0 0V98" stroke="#f8f8ed" stroke-width="1.5"/>';
let prevIdx=-1;
function sync(t=vid.currentTime){
 t=Math.min(11.999,Math.max(0,t||0));let f=Math.min(288,Math.floor(t*24+1e-6)+1);
 const idx=f,s=controlAtFrame(f);
 const j=plan.findIndex(q=>q.out>=f);
 $('#dt').textContent=timer(t);$('#df').textContent=fid(f);
 $('#demoName').textContent=num(j+1)+'　'+['Look back','Chase lamps','Fixed pan','Correction','Left kerb','Overhead','Pull away'][j]+'  ·  '+plan[j].mm+' mm';
 if(idx!==prevIdx){
  let values=[['RPM',s.rpm+' rpm'],['Gear',s.gear],['Pressure',s.brake.toFixed(1)+' bar'],['Steering',s.steer.toFixed(1)+'°'],['Wheels',s.front_deg.toFixed(1)+'°'],['Yaw',s.yaw.toFixed(1)+'°/s']];
  $('#readout').innerHTML=values.map(([a,b],i)=>'<div><small>'+a+'</small><b class="'+(s.light&&i===2?'hot':'')+'">'+b+'</b></div>').join('');prevIdx=idx
 }
 $('#playhead').setAttribute('transform','translate('+t*30+' 0)');$('#seek').value=Math.round(t*1000);
 all('#jumps button').forEach(b=>snap(b,Math.abs(+b.dataset.t-t)<.09));
}
let raf=0;
function follow(){if(until&&vid.currentTime>=until){vid.pause();until=0}sync();if(!vid.paused&&!vid.ended)raf=requestAnimationFrame(follow)}
vid.onplay=()=>{cancelAnimationFrame(raf);follow()};
vid.onseeked=vid.ontimeupdate=()=>sync();sync(0);
function locate(t){until=0;solo.pause();vid.pause();vid.currentTime=t;sync(t)}
listen($('#jumps'),b=>locate(+b.dataset.t));$('#seek').oninput=e=>locate(e.target.value/1000);
const solo=$('#solo');
let clip, soloRAF=0, until=0;
solo.volume=.35;
clips.forEach((c,i)=>{let b=document.createElement('button');b.textContent=c.label;b.dataset.i=i;$('#earSteps').append(b)});
function soundTime(){
 let elapsed=Math.min(solo.currentTime||0,clip.stop-clip.start);
 let ratio=elapsed/(clip.stop-clip.start);
 $('#earPosition').textContent=(clip.start+elapsed).toFixed(3)+' s';
 $('#audioscrub').value=Math.round(1000*ratio);
 $('#cursor').setAttribute('x',ratio*598);
}
function hearTick(){soundTime();if(!solo.paused&&!solo.ended)soloRAF=requestAnimationFrame(hearTick)}
steps('#earSteps',3,i=>{
 solo.pause();if(until){vid.pause();until=0}
 clip=clips[i];solo.src=file('assets/ear/'+clip.key+'.wav');solo.load();
 $('#soundFile').textContent=clip.stem+'.wav';$('#soundLevel').textContent=clip.peak_db.toFixed(1)+' dBFS';
 $('#earAt').textContent=clip.at.toFixed(2)+' s   /   '+fid(Math.floor(clip.at*24)+1);
 $('#earNote').textContent=clip.note;
 $('#monitorGain').textContent='Gain ×'+clip.mult;
 $('#earStart').textContent=clip.start.toFixed(2)+' s';$('#earEnd').textContent=clip.stop.toFixed(2)+' s';
 $('#wave').innerHTML='<path d="M0 50H600" stroke="#495653"/><path d="'+clip.wave.map((v,i)=>'M'+(i*3+1)+' '+(50-48*v).toFixed(2)+'v'+(96*v).toFixed(2)).join('')+'" fill="none" stroke="#91d8b3" stroke-width="2.1"/><rect width="2" height="100" id="cursor" fill="#ffb36b"/>';
 soundTime()
});
solo.onplay=()=>{vid.pause();until=0;$('#hear').textContent='Ⅱ Pause';cancelAnimationFrame(soloRAF);hearTick()};
solo.onpause=()=>{$('#hear').textContent='▶ Solo stem';cancelAnimationFrame(soloRAF);soundTime()};
solo.onseeked=solo.ontimeupdate=soundTime;
$('#audioscrub').oninput=e=>{solo.currentTime=(clip.stop-clip.start)*e.target.value/1000;soundTime()};
$('#hear').onclick=()=>{if(solo.paused){if(solo.ended)solo.currentTime=0;solo.play().catch(()=>{$('#hear').textContent='Try again'})}else solo.pause()};
$('#whole').onclick=()=>{
 solo.pause();until=0;vid.pause();vid.currentTime=clip.start;until=clip.stop;
 $('.lab').scrollIntoView({block:'center'});vid.play().catch(()=>{until=0;vid.controls=true})
};
vid.addEventListener('play',()=>solo.pause());
vid.addEventListener('seeking',()=>{if(until&&(vid.currentTime<clip.start-.01||vid.currentTime>until+.04))until=0});
function showCredits(){
 if(location.hash==='#credits'||location.hash==='#mit')$('#credits').open=true;
}
window.addEventListener('hashchange',showCredits);showCredits();
all('pre').forEach(pre=>{
 let wrap=document.createElement('div');wrap.className='codewrap';pre.before(wrap);
 const label=document.createElement('div');label.className='codelabel';label.textContent=((pre.querySelector('code')?.className||'text').replace('language-','')||'text').toUpperCase();
 const copy=document.createElement('button');copy.textContent='Copy';
 copy.onclick=async()=>{
    let ok=false;
    try{await navigator.clipboard.writeText(pre.textContent);ok=true}catch(e){
      const r=document.createRange();r.selectNodeContents(pre);window.getSelection().removeAllRanges();window.getSelection().addRange(r);
      try{ok=document.execCommand('copy')}catch(e){}
    }
    copy.textContent=ok?'Copied':'Selected, copy manually';setTimeout(()=>copy.textContent='Copy',2000)
 };
 label.append(copy);wrap.append(label,pre)
});
const chapters=all('.chapters article'), nav=all('.barin nav a'),toc=all('.toc nav a');
function markLocation(){
 const y=$('.bar').offsetHeight+85;
 const lastBefore=xs=>xs.reduce((n,x,i)=>x.getBoundingClientRect().top<y?i:n,0);
 const current=lastBefore(nav.map(a=>$(a.hash))),ch=lastBefore(chapters);
 nav.forEach((a,i)=>a.classList.toggle('on',current===i));toc.forEach((a,i)=>a.classList.toggle('on',ch===i));
}
document.addEventListener('scroll',markLocation,{passive:true});markLocation();
const index=all('.chapters h3,.chapters h4').map(el=>{
 let p=el.nextElementSibling,s='';
 while(p && !p.matches('h3,h4')){s+=p.textContent+' ';p=p.nextElementSibling}
 return [el.id,el.closest('article').querySelector('h2').textContent.slice(0,2)+'　'+el.textContent,s]
});
function results(){
 const v=$('#query').value.trim().toLowerCase(),root=$('#hits');root.replaceChildren();
 for(const [id,title,copy] of index){
   let i=copy.toLowerCase().indexOf(v);
   if(i<0&&!title.toLowerCase().includes(v))continue;
   let a=document.createElement('a');a.href='#'+id;a.textContent=title;
   let p=document.createElement('p');p.textContent=(i>25?'…':'')+copy.substring(Math.max(0,i-25),Math.max(0,i-25)+80)+'…';
   a.append(p);a.onclick=()=>$('#find').close();root.append(a)
 }
 if(!root.children.length)root.textContent='No matching section. Try “countersteer”, “camera” or “pan”.'
}
$('#search').onclick=()=>{$('#find').showModal();results();$('#query').focus();$('#query').select()};
$('#query').oninput=results;$('#query').onkeydown=e=>{if(e.key==='Enter')$('#hits a')?.click()};
document.addEventListener('keydown',e=>{
 if(e.defaultPrevented||e.ctrlKey||e.metaKey||e.altKey||e.target.matches('input,select,textarea,video')||$('dialog[open]'))return;
 if(e.key==='/'){e.preventDefault();$('#search').click()}
 if($('#shots').getBoundingClientRect().bottom>window.innerHeight*.5 && ['ArrowLeft','ArrowRight'].includes(e.key)){e.preventDefault();relative(e.key==='ArrowLeft'?-1:1)}
});

// Keep the same chapter or exercise when switching language offline.
const languageLink = document.querySelector('.locale');
if (languageLink) {
 const target = languageLink.getAttribute('href');
 const syncLanguage = () => { languageLink.href = target + location.hash; };
 syncLanguage();
 window.addEventListener('hashchange', syncLanguage);
}
