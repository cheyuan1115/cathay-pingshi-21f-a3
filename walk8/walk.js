import * as T from '../assets/vendor/three/build/three.module.js';

const $=id=>document.getElementById(id);
const renderer=new T.WebGLRenderer({antialias:false,powerPreference:'high-performance'});
const motionMenu=$('motion');
const localPreview=['localhost','127.0.0.1'].includes(location.hostname);
if(localPreview) motionMenu.add(new Option('走動 3840 · 電腦','3840'));
const requestedMotion=new URLSearchParams(location.search).get('motion');
const supports5k=renderer.capabilities.maxTextureSize>=5120;
motionMenu.querySelector('[value="5120"]').disabled=!supports5k;
const selectedMotion=[...motionMenu.options].some(option=>option.value===requestedMotion) ? Number(requestedMotion) : 1280;
const motionWidth=selectedMotion===5120&&!supports5k?2560:selectedMotion;
const fullResolutionMotion=motionWidth===5120;
const motionFolder=({1280:'quick/',2560:'motion2560/',3840:'motion3840/',5120:'views/'})[motionWidth];
const previewCacheLimit=fullResolutionMotion?4:motionWidth===1280?14:8;
motionMenu.value=String(motionWidth);
motionMenu.onchange=()=>{
 const url=new URL(location.href);
 url.searchParams.set('motion',motionMenu.value);
 location.assign(url);
};
const rooms=[
 ['客廳與餐廳',0,0],['玄關',407,Math.PI],['餐廳',152,-1.8],['廚房',534,-.8],
 ['客廳與陽台',67,Math.PI],['景觀陽台',38,Math.PI],['走廊',466,-1.57],
 ['主臥',132,Math.PI],['更衣工作室',201,Math.PI],['次臥',468,-1.25],
 ['主衛',418,-2.4],['客衛',242,0],['工作陽台',34,-1.4],['客衛淋浴區',373,Math.PI],['主衛浴缸旁',190,1.55]];
rooms.forEach(([label],i)=>$('room').add(new Option(label,i)));
renderer.setPixelRatio(Math.min(1.75,devicePixelRatio));
renderer.xr.enabled=true;
renderer.xr.setReferenceSpaceType('local');
renderer.xr.setFramebufferScaleFactor(1);
const canvas=renderer.domElement;
document.body.prepend(canvas);
const scene=new T.Scene(),rig=new T.Group(),camera=new T.PerspectiveCamera(77,1,.02,100);
rig.add(camera);scene.add(rig);
function resize(){
 if(renderer.xr.isPresenting)return;
 renderer.setSize(innerWidth,innerHeight);
 camera.aspect=innerWidth/innerHeight;camera.updateProjectionMatrix();
}
resize();window.addEventListener('resize',resize);
const [data,mask]=await Promise.all([fetch('./nav.json').then(r=>r.json()),image('paths.png')]);
const {points}=data;
const map=document.createElement('canvas');
map.width=mask.width;map.height=mask.height;
const ctx=map.getContext('2d');ctx.drawImage(mask,0,0);
const pixels=ctx.getImageData(0,0,map.width,map.height).data;
const free=(x,z)=>x>=0&&z>=0&&x<14&&z<14&&pixels[4*(Math.round(z*100)*map.width+Math.round(x*100))]>128;
function clearPath(x,z,ex,ez){
 const steps=Math.ceil(Math.hypot(ex-x,ez-z)*110);
 for(let i=1;i<steps;i++)if(!free(x+(ex-x)*i/steps,z+(ez-z)*i/steps))return false;
 return true;
}
function image(url){
 return new Promise((resolve,reject)=>{
  const im=new Image();im.decoding='async';
  im.onload=()=>resolve(im);im.onerror=()=>reject(new Error(url));im.src=url;
 });
}
function texture(im){
 const t=new T.Texture(im);
 t.generateMipmaps=false;t.minFilter=T.LinearFilter;t.magFilter=T.LinearFilter;
 t.wrapS=T.RepeatWrapping;t.needsUpdate=true;
 return t;
}
// Texture coordinates in the two captured views are reprojected per eye.
// Limit displacement at silhouettes; a panorama cannot see behind occluders.
const U={};
for(const n of ['a','b']){
 U[n+'Color']={value:null};U[n+'Depth']={value:null};U[n+'Origin']={value:new T.Vector3()};
}
U.blend={value:0};
const surface=new T.ShaderMaterial({
 uniforms:U,depthTest:false,depthWrite:false,side:T.DoubleSide,
 vertexShader:`
 uniform sampler2D aDepth,bDepth;
 uniform vec3 aOrigin,bOrigin;
 varying vec2 p,q;
 vec2 warp(vec3 d,vec3 origin,sampler2D depthTex){
   float code=texture2D(depthTex,uv).r;
   float inv=code/max(.01,1.-code);
   vec3 shift=(cameraPosition-origin)*inv;
   shift*=min(1.,.18/max(.00001,length(shift)));
   vec3 ray=normalize(d+shift);
   float u=atan(ray.x,-ray.z)/6.2831853+.5;
   u-=floor(u-uv.x+.5);
   return vec2(u,asin(clamp(ray.y,-1.,1.))/3.14159265+.5);
 }
 void main(){
   float lon=(uv.x-.5)*6.2831853,lat=(uv.y-.5)*3.14159265;
   vec3 d=vec3(sin(lon)*cos(lat),sin(lat),-cos(lon)*cos(lat));
   p=warp(d,aOrigin,aDepth);q=warp(d,bOrigin,bDepth);
   gl_Position=projectionMatrix*vec4(mat3(viewMatrix)*d,1.);
 }`,
 fragmentShader:`
 uniform sampler2D aColor,bColor;
 uniform float blend;
 varying vec2 p,q;
 void main(){
   vec3 rgb=texture2D(aColor,p).rgb;
   if(blend>0.)rgb=mix(rgb,texture2D(bColor,q).rgb,blend);
   gl_FragColor=vec4(rgb,1.);
 }`
});
const sphere=new T.Mesh(new T.PlaneGeometry(2,2,288,144),surface);
sphere.frustumCulled=false;sphere.visible=false;scene.add(sphere);
const cache=new Map();
let focus=0,active=null,incoming=null,fadeStart=0,lastMove=0,selected=0,jumping=false;
let x=points[0][0],z=points[0][1],yaw=0,pitch=-.1;
function request(id,hi=false){
 const key=id+(hi?'h':'l');
 let item=cache.get(key);
 if(item){item.used=performance.now();return item;}
 item={id,hi,key,used:performance.now()};cache.set(key,item);
 const quick=hi?request(id):null;
 item.promise=Promise.all([
   image((hi?'views/':motionFolder)+id+'.jpg'),
   hi?quick.promise.then(()=>{if(!quick.source)throw Error('depth '+id);return quick.source}):image('views/'+id+'.png')
 ]).then(([color,depth])=>{
   if(cache.get(key)!==item || !depth)return;
   item.source=depth;item.color=texture(color);item.depth=texture(depth);item.ready=true;
 }).catch(e=>{
   console.warn('環景載入失敗',e.message);item.failed=true;
   setTimeout(()=>{if(cache.get(key)===item)cache.delete(key)},4000);
 });
 return item;
}
function prune(){
 const sorted=[...cache.values()].sort((a,b)=>b.used-a.used);
 let big=0,small=0;
 for(const it of sorted){
  const kept=it.hi?++big<=1:++small<=previewCacheLimit;
  if(kept||it===active||it===incoming||it.id===focus)continue;
  cache.delete(it.key);it.color?.dispose();it.depth?.dispose();
 }
}
function bind(n,item){
 U[n+'Color'].value=item.color;U[n+'Depth'].value=item.depth;
 const [ox,oz]=points[item.id];U[n+'Origin'].value.set(ox,0,oz);
}
function use(item,now){
 if(!item?.ready||item===active||incoming)return;
 if(!active||jumping){
  active=item;bind('a',item);bind('b',item);sphere.visible=true;
  $('loader').hidden=true;$('vr').disabled=false;jumping=false;
 }else{
  incoming=item;bind('b',incoming);fadeStart=now;
 }
}
let lastScan=-1e5,lastPrefetch=-1e5;
function sample(now,vx,vz){
 if(incoming){
  const f=Math.min(1,Math.max(0,(now-fadeStart)/(active.id===incoming.id?175:135)));
  U.blend.value=f*f*(3-2*f);
  if(f>=1){active=incoming;incoming=null;bind('a',active);U.blend.value=0;}
 }
 if(now-lastScan<45)return;
 lastScan=now;
 let best=focus,score=Math.hypot(x-points[focus][0],z-points[focus][1])-.032;
 const near=[];
 for(let i=0;i<points.length;i++){
  const [u,v]=points[i],d=Math.hypot(u-x,v-z);
  if(d>1.15)continue;
  if(d<score&&clearPath(x,z,u,v)){score=d;best=i;}
  near.push([i,Math.hypot(u-x-vx*.45,v-z-vz*.45)]);
 }
 focus=best;
 const lo=request(focus),rest=now-lastMove>280;
 const hi=rest&&!fullResolutionMotion&&supports5k?request(focus,true):null;
 if(hi?.ready)use(hi,now);
 else if(active?.id!==focus||jumping)use(lo,now);
 if(lo.failed&&!lo.ready){$('loader').textContent='連線中斷，正在重試…';$('loader').hidden=false;}
 else if(active&&!jumping)$('loader').hidden=true;
 if(now-lastPrefetch>180){
  lastPrefetch=now;
  near.sort((a,b)=>a[1]-b[1]);
  for(const [i] of near.slice(0,fullResolutionMotion?3:6))request(i);
  prune();
 }
 if(active){
  const s='方案八 · '+(active.hi||fullResolutionMotion?'5K':'漫遊')+'　'+(active.id+1)+' / '+points.length;
  if($('status').textContent!==s)$('status').textContent=s;
 }
}
function jump(i,point){
 selected=(i+rooms.length)%rooms.length;$('room').value=String(selected);
 const id=point??rooms[selected][1],angle=point===undefined?rooms[selected][2]:yaw;
 focus=id;[x,z]=points[id];yaw=angle;pitch=-.10;
 incoming=null;U.blend.value=0;lastScan=-1e5;lastMove=0;
 jumping=true;$('loader').textContent='前往'+rooms[selected][0]+'…';$('loader').hidden=false;
 request(id);
}
$('room').onchange=()=>{jump(Number($('room').value));$('room').blur()};
const plan=await image('plan.png');
const base=document.createElement('canvas');base.width=base.height=700;
const brush=base.getContext('2d');
brush.fillStyle="white";brush.fillRect(0,0,700,700);brush.drawImage(plan,44,6,700,700);
brush.globalCompositeOperation='multiply';brush.fillStyle='#e8e6dd';brush.fillRect(0,0,700,700);
brush.globalCompositeOperation='source-over';
for(const [u,v] of points){
 brush.fillStyle='#288678';brush.beginPath();brush.arc(44+u*50,6+v*50,4.2,0,Math.PI*2);brush.fill();
}
$('mapBtn').onclick=()=>{
 $('atlas').hidden=!$('atlas').hidden;
 $('mapBtn').setAttribute('aria-expanded',String(!$('atlas').hidden));
 $('mapBtn').textContent=$('atlas').hidden?'平面圖':'關閉地圖';
};
const chart=$('map').getContext('2d');
function drawMap(){
 if($('atlas').hidden)return;
 chart.drawImage(base,0,0);chart.save();
 chart.translate(44+x*50,6+z*50);chart.rotate(-yaw);
 chart.fillStyle='#da4e16';chart.strokeStyle='white';chart.lineWidth=3;
 chart.beginPath();chart.moveTo(0,-23);chart.lineTo(-14,15);chart.lineTo(0,9);chart.lineTo(14,15);chart.closePath();
 chart.fill();chart.stroke();chart.restore();
}
$('map').onclick=e=>{
 const rect=$('map').getBoundingClientRect();
 const u=((e.clientX-rect.left)*700/rect.width-44)/50,v=((e.clientY-rect.top)*700/rect.height-6)/50;
 function closest(list,dist){let best=0;list.forEach((o,i)=>{if(dist(o)<dist(list[best]))best=i;});return best}
 const id=closest(points,([a,b])=>Math.hypot(a-u,b-v));
 const room=closest(rooms,([,j])=>Math.hypot(points[j][0]-u,points[j][1]-v));
 jump(room,id);$('mapBtn').click();
};
const held=new Set();
const taps=new Map();
window.onkeydown=e=>{
 if(e.key==='Escape'&&!$('atlas').hidden){$('mapBtn').click();return}
 if(e.target.tagName==='SELECT' && e.key.startsWith('Arrow'))return;
 held.add(e.code);
};
window.onkeyup=e=>held.delete(e.code);
window.onblur=()=>{held.clear();taps.clear()};
for(const el of document.querySelectorAll('[data-key]')){
 el.onpointerdown=e=>{el.setPointerCapture(e.pointerId);held.add(el.dataset.key);taps.set(el.dataset.key,performance.now()+120);};
 el.onpointerup=el.onpointercancel=el.onlostpointercapture=()=>held.delete(el.dataset.key);
}
let drag=null;
canvas.onpointerdown=e=>{drag=[e.clientX,e.clientY];canvas.setPointerCapture(e.pointerId)};
canvas.onpointermove=e=>{
 if(!drag||renderer.xr.isPresenting)return;
 yaw+=(e.clientX-drag[0])*.004;pitch=T.MathUtils.clamp(pitch+(e.clientY-drag[1])*.004,-1.5,1.5);
 drag=[e.clientX,e.clientY];
};
canvas.onpointerup=canvas.onlostpointercapture=()=>drag=null;
const fwd=new T.Vector3();
let locked=false,prev=0,settle=0;
function draw(now,frame){
 if(document.getElementById('stereoDialog')?.open){prev=now;return;}
 const down=k=>held.has(k)||(taps.get(k)||0)>performance.now();
 const dt=prev?Math.min(.06,(now-prev)/1000):0;prev=now;
 let forward=Number(down('KeyW')||down('ArrowUp'))-Number(down('KeyS')||down('ArrowDown'));
 let side=Number(down('KeyD'))-Number(down('KeyA'));
 let tracked=0;
 yaw+=dt*1.65*(Number(down('ArrowLeft'))-Number(down('ArrowRight')));
 if(frame){
  const pose=frame.getViewerPose(renderer.xr.getReferenceSpace());
  if(!pose)return;
  fwd.set(0,0,-1).applyQuaternion(pose.transform.orientation);
  tracked=Math.atan2(-fwd.x,-fwd.z);
  for(const src of frame.session.inputSources){
   const g=src.gamepad;if(!g)continue;
   const a=g.axes,h=a[2]||a[0]||0,v=a[3]||a[1]||0;
   if(Math.abs(v)>.16&&Math.abs(v)>Math.abs(forward))forward=-v;
   if(src.handedness==='right'){
    if(Math.abs(h)<.3)locked=false;
    if(!locked&&Math.abs(h)>.7){yaw-=Math.sign(h)*Math.PI/6;locked=true;}
    if(g.buttons[4]?.pressed)forward=1;
    if(g.buttons[5]?.pressed)forward=-1;
   }else if(Math.abs(h)>.16)side=h;
  }
  // Virtual camera is at standing eye height. Keep binocular offsets and small
  // head translations without allowing tracking origin drift to cross walls.
  const pos=pose.transform.position;
  rig.position.set(-pos.x,-pos.y,-pos.z).applyAxisAngle(up,yaw);
  rig.position.x+=x;rig.position.z+=z;
 }else{
  camera.position.set(0,0,0);camera.rotation.set(pitch,0,0);
  rig.position.set(x,0,z);
 }
 const theta=yaw+tracked,speed=.83/Math.max(1,Math.hypot(forward,side));
 const vx=(side*Math.cos(theta)-forward*Math.sin(theta))*speed;
 const vz=(-forward*Math.cos(theta)-side*Math.sin(theta))*speed;
 if(!jumping && active && (vx||vz)){
  const startX=x,startZ=z;
  // Never drift far enough from the last available capture to see through a wall.
  const [a,b]=points[active.id];
  const valid=(u,v)=>free(u,v)&&Math.hypot(u-a,v-b)<.48&&clearPath(x,z,u,v);
  if(valid(x+vx*dt,z))x+=vx*dt;
  if(valid(x,z+vz*dt))z+=vz*dt;
  if(x!==startX||z!==startZ)lastMove=now;
 }
 if(jumping && active){rig.position.x=points[active.id][0];rig.position.z=points[active.id][1];}
 sample(now,vx,vz);
 // At rest ease the virtual lens back to the exact capture point for straight edges.
 const still=now-lastMove>150 && active?.id===focus;
 settle+=((still?1:0)-settle)*(1-Math.exp(-dt*10));
 if(active && !jumping){
  rig.position.x+=(points[active.id][0]-x)*settle;
  rig.position.z+=(points[active.id][1]-z)*settle;
 }
 rig.rotation.y=yaw;drawMap();
 renderer.render(scene,camera);
}
const up=new T.Vector3(0,1,0);
if(navigator.xr?.isSessionSupported)navigator.xr.isSessionSupported('immersive-vr').then(ok=>{
 if(ok){$('vr').hidden=false;$('hint').innerHTML='搖桿上下前後走　·　右搖桿左右轉<br>左右扳機切換房間　·　A 前進　B 後退';}
}).catch(()=>{});
$('vr').onclick=async()=>{
 try{
  const session=await navigator.xr.requestSession('immersive-vr');
  session.addEventListener('select',e=>jump(selected+(e.inputSource.handedness==='right'?1:-1)));
  session.addEventListener('end',()=>{held.clear();locked=false;setTimeout(resize,100)});
  await renderer.xr.setSession(session);renderer.xr.setFoveation(.35);
 }catch(e){$('hint').textContent='VR 啟動失敗，請確認瀏覽器已允許沉浸式 VR。';}
};
jump(0);renderer.setAnimationLoop(draw);
