const {chromium}=require('playwright-core'),fs=require('fs'),path=require('path');
const src=fs.readFileSync('index.html','utf8');
(async()=>{
const b=await chromium.launch({channel:'chrome',args:['--enable-gpu','--ignore-gpu-blocklist','--use-angle=metal']});
try{
const p=await b.newPage({viewport:{width:640,height:440}});
p.on('pageerror',e=>console.log(e.message));p.on('console',m=>{if(['error','log'].includes(m.type()))console.log(m.text().slice(0,350))});
await p.route('http://localhost:8765/?**',async r=>{
const html=src.replace('renderer.setAnimationLoop(animate);',fs.readFileSync('tools/walk8/shoot.js','utf8')+'\nrenderer.setAnimationLoop(animate);');
await r.fulfill({contentType:'text/html',body:html});
});
await p.goto('http://localhost:8765/?style=pullout&walk=1&vr=1&quality=max&cam=living',{waitUntil:'networkidle',timeout:60000});
await p.getByText('4K 光影已載入').waitFor();
await p.evaluate(()=>window.setup8());
const save=(f,d)=>fs.writeFileSync(f,Buffer.from(d.split(',')[1],'base64'));
if(process.argv[2]==='map'){
 save('tools/walk8/mask.png',await p.evaluate(()=>window.floor8()));return
}
const points=JSON.parse(fs.readFileSync('walk8/nav.json')).points;
const ids=process.argv.length>2?process.argv.slice(2).map(Number):points.map((_,i)=>i);
for(const i of ids){
 const name='walk8/views/'+i;
 if(fs.existsSync(name+'.jpg') && fs.existsSync(name+'.png'))continue;
 const t=Date.now();
 const [color,depth]=await p.evaluate(pt=>window.shoot8(...pt),points[i]);
 save(name+'.png',depth);save(name+'.jpg',color);
 console.log(i,Date.now()-t,Math.round(.75*(color.length+depth.length)/1024));
}
}finally{await b.close()}
})();
