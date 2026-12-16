window.setup8=()=>{
  renderer.setAnimationLoop(null);
  syncBakedSurfaces();
  renderer.setPixelRatio(1);
  renderer.setSize(1400,1400,false);
  const gl=renderer.getContext();
  console.log(gl.getParameter(gl.getExtension('WEBGL_debug_renderer_info').UNMASKED_RENDERER_WEBGL));
  scene.updateMatrixWorld(true);
};
window.floor8=()=>{
 const canvas=document.createElement('canvas');canvas.width=canvas.height=1400;
 const ctx=canvas.getContext('2d');ctx.fillStyle='white';ctx.fillRect(0,0,1400,1400);ctx.fillStyle='black';ctx.lineWidth=1.5;
 const q=[0,1,2].map(()=>new THREE.Vector3());
 scene.traverseVisible(o=>{
  if(!o.isMesh||o.material.colorWrite===false||o.material===shadowPlaneMat)return;
  const g=o.geometry,idx=g.index,a=g.attributes.position;
  ctx.beginPath();
  for(let i=0;i<(idx?.count||a.count);i+=3){
    for(let j=0;j<3;j++)q[j].fromBufferAttribute(a,idx?idx.getX(i+j):i+j).applyMatrix4(o.matrixWorld);
    if(q.every(v=>v.y<.095)||q.every(v=>v.y>1.77))continue;
    ctx.moveTo(q[0].x*100,q[0].z*100);ctx.lineTo(q[1].x*100,q[1].z*100);ctx.lineTo(q[2].x*100,q[2].z*100);ctx.closePath();
  }
  ctx.fill();ctx.stroke();
 });
 return canvas.toDataURL()
};
const targets8=Array.from({length:6},()=>{
 const t=new THREE.WebGLRenderTarget(1664,1664,{type:THREE.HalfFloatType});
 t.depthTexture=new THREE.DepthTexture(1664,1664,THREE.UnsignedIntType);
 return t;
});
const eye8=new THREE.PerspectiveCamera(90,1,.045,2200);
const stitch8=new THREE.Scene(), ortho8=new THREE.OrthographicCamera(-1,1,1,-1,0,2);
const uniforms8={depthOnly:{value:false}};
targets8.forEach((t,i)=>{uniforms8['c'+i]={value:t.texture};uniforms8['d'+i]={value:t.depthTexture}});
const mat8=new THREE.ShaderMaterial({uniforms:uniforms8,
 vertexShader:'varying vec2 st;void main(){st=uv;gl_Position=vec4(position.xy,0.,1.);}',
 fragmentShader:`
 varying vec2 st;uniform bool depthOnly;
 uniform sampler2D c0,c1,c2,c3,c4,c5,d0,d1,d2,d3,d4,d5;
 void main(){
 float a=(st.x-.5)*6.283185307, b=(st.y-.5)*3.14159265;
 vec3 d=vec3(sin(a)*cos(b),sin(b),-cos(a)*cos(b)),v=abs(d);
 float f=max(v.x,max(v.y,v.z));d*=.5/f;
 vec2 u;vec3 col;float z;
 if(v.x>=v.y&&v.x>=v.z){
 if(d.x>0.){u=d.zy+.5;col=texture2D(c0,u).rgb;z=texture2D(d0,u).r;}
 else{u=vec2(-d.z,d.y)+.5;col=texture2D(c1,u).rgb;z=texture2D(d1,u).r;}
 }else if(v.y>=v.z){
 if(d.y>0.){u=-d.xz+.5;col=texture2D(c2,u).rgb;z=texture2D(d2,u).r;}
 else{u=vec2(-d.x,d.z)+.5;col=texture2D(c3,u).rgb;z=texture2D(d3,u).r;}
 }else{
 if(d.z>0.){u=vec2(-d.x,d.y)+.5;col=texture2D(c4,u).rgb;z=texture2D(d4,u).r;}
 else{u=d.xy+.5;col=texture2D(c5,u).rgb;z=texture2D(d5,u).r;}
 }
 float distanceM=.045*2200./(2200.-z*(2200.-.045))/f;
 gl_FragColor=vec4(col,1.);
 #include <tonemapping_fragment>
 #include <colorspace_fragment>
 if(depthOnly)gl_FragColor=vec4(vec3(1./(1.+distanceM)),1.);
 }`});
stitch8.add(new THREE.Mesh(new THREE.PlaneGeometry(2,2),mat8));
window.shoot8=(x,z)=>{
 eye8.position.set(x,1.62,z);
 for(let i=0;i<6;i++){
   const [dir,up]=EQ_DIRS[i];eye8.up.set(...up);
   eye8.lookAt(x+dir[0],1.62+dir[1],z+dir[2]);
   renderer.setRenderTarget(targets8[i]);renderer.render(scene,eye8);
 }
 renderer.setRenderTarget(null);
 function frame(w,depth){
  renderer.setSize(w,w/2,false);uniforms8.depthOnly.value=depth;renderer.render(stitch8,ortho8);
  return renderer.domElement.toDataURL(depth?'image/png':'image/jpeg',.83)
 }
 return [frame(5120,false),frame(768,true)];
};
