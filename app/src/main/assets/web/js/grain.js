/* DVLP - film grain as the LAST step of the picture: the frame, the borders and the date stamp are composited first, then grain goes over everything.
   One GLSL pass (own small WebGL2 context) and a JS twin with the same hash/noise (compatibility mode, or if the context cannot be had).
   Parameters gp = {amt 0..1, cells (grain cells along the short edge: 800 / size), chroma 0..1}. Everything is relative to the picture, so preview == export. */
window.FL=window.FL||{};
FL.GRAIN_CELLS=800;
FL.grainParams=function(amt,size,chroma){ return amt>0?{amt:amt,cells:FL.GRAIN_CELLS/Math.max(.2,size||1),chroma:chroma||0}:null; };

/* ---- CPU twin ---- */
FL._pcg=function(v){let s=(Math.imul(v>>>0,747796405)+2891336653)>>>0;const w=Math.imul(((s>>>((s>>>28)+4))^s)>>>0,277803737)>>>0;return ((w>>>22)^w)>>>0;};
FL._hsh=function(x,y){const pcg=FL._pcg;return pcg((Math.imul(x>>>0,1973)+pcg((y+9277)>>>0))>>>0)/4294967295;};
FL._vn=function(px,py){const hsh=FL._hsh,ix=Math.floor(px),iy=Math.floor(py);let fx=px-ix,fy=py-iy;fx=fx*fx*(3-2*fx);fy=fy*fy*(3-2*fy);
  const a=hsh(ix,iy),b=hsh(ix+1,iy),c=hsh(ix,iy+1),d=hsh(ix+1,iy+1);return (a+(b-a)*fx)*(1-fy)+(c+(d-c)*fx)*fy;};
FL._cpuCv=null;
FL.grainCPU=function(src,W,H,gp){
  const cv=FL._cpuCv||(FL._cpuCv=document.createElement('canvas')); cv.width=W; cv.height=H;
  const ctx=cv.getContext('2d',{willReadFrequently:true}); ctx.drawImage(src,0,0,W,H);
  const im=ctx.getImageData(0,0,W,H),d=im.data,vn=FL._vn,asp=W/H,kx=Math.max(asp,1)*gp.cells,ky=Math.max(1/asp,1)*gp.cells,ch=gp.chroma,amp=gp.amt*.7*255;
  for(let y=0;y<H;y++){
    for(let x=0,k=y*W*4;x<W;x++,k+=4){
      const px=(x+.5)/W*kx,py=(1-(y+.5)/H)*ky;
      const n=(vn(px,py)+vn(px*2.03+17,py*2.03+17))*.5-.5;
      const l=(.2126*d[k]+.7152*d[k+1]+.0722*d[k+2])/255,q=2*l-1,w=.35+.65*(1-q*q);
      let nr=n,ng=n,nb=n;
      if(ch>0){
        const cr=(vn(px+311,py+57)+vn(px*2.03+131,py*2.03+29))*.5-.5,cg=(vn(px+97,py+211)+vn(px*2.03+53,py*2.03+241))*.5-.5,cb=(vn(px+171,py+389)+vn(px*2.03+307,py*2.03+73))*.5-.5;
        nr=n+(cr-n)*ch; ng=n+(cg-n)*ch; nb=n+(cb-n)*ch;
      }
      const a=amp*w;
      d[k]+=nr*a; d[k+1]+=ng*a; d[k+2]+=nb*a;
    }
  }
  ctx.putImageData(im,0,0); return cv;
};

/* ---- GPU ---- */
FL.GLSL_GRAIN=`#version 300 es
precision highp float; precision highp int;
uniform sampler2D u_src; uniform float u_grain,u_cells,u_chroma,u_aspect; in vec2 v_uv; out vec4 o;
uint pcg(uint v){ uint s=v*747796405u+2891336653u; uint w=((s>>((s>>28u)+4u))^s)*277803737u; return (w>>22u)^w; }
float hsh(vec2 p){ ivec2 i=ivec2(floor(p)); return float(pcg(uint(i.x)*1973u+pcg(uint(i.y)+9277u)))/4294967295.; }
float vnoise(vec2 p){ vec2 f=fract(p); vec2 u=f*f*(3.-2.*f); vec2 i=floor(p);
  return mix(mix(hsh(i),hsh(i+vec2(1,0)),u.x),mix(hsh(i+vec2(0,1)),hsh(i+vec2(1,1)),u.x),u.y); }
float gn(vec2 p,vec2 a,vec2 b){ return (vnoise(p+a)+vnoise(p*2.03+b))*.5-.5; }
void main(){
  vec3 g=texture(u_src,v_uv).rgb;
  vec2 p=v_uv*vec2(max(u_aspect,1.),max(1./u_aspect,1.))*u_cells;
  float n=gn(p,vec2(0.),vec2(17.));
  vec3 nn=vec3(n);
  if(u_chroma>0.) nn=mix(nn,vec3(gn(p,vec2(311.,57.),vec2(131.,29.)),gn(p,vec2(97.,211.),vec2(53.,241.)),gn(p,vec2(171.,389.),vec2(307.,73.))),u_chroma);
  float l=dot(g,vec3(.2126,.7152,.0722));
  float w=.35+.65*(1.-pow(2.*l-1.,2.));            // strongest in the mid-tones
  o=vec4(clamp(g+nn*u_grain*.7*w,0.,1.),1.);
}`;
FL.makeGrain=function(){
  const G={kind:'cpu',lost:false};
  let cv=null,gl=null,P=null,tex=null,U=null,vs=null;
  const VS=`#version 300 es
out vec2 v_uv;
void main(){ vec2 p=vec2(float((gl_VertexID<<1)&2),float(gl_VertexID&2)); v_uv=p; gl_Position=vec4(p*2.-1.,0.,1.); }`;
  function build(){
    const sh=(t,s)=>{const x=gl.createShader(t);gl.shaderSource(x,s);gl.compileShader(x);if(!gl.getShaderParameter(x,gl.COMPILE_STATUS))throw new Error(gl.getShaderInfoLog(x));return x;};
    P=gl.createProgram(); gl.attachShader(P,sh(gl.VERTEX_SHADER,VS)); gl.attachShader(P,sh(gl.FRAGMENT_SHADER,FL.GLSL_GRAIN)); gl.linkProgram(P);
    if(!gl.getProgramParameter(P,gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(P));
    U={}; const n=gl.getProgramParameter(P,gl.ACTIVE_UNIFORMS); for(let i=0;i<n;i++){const a=gl.getActiveUniform(P,i);U[a.name]=gl.getUniformLocation(P,a.name);}
    tex=gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D,tex);
    gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
  }
  try{
    cv=document.createElement('canvas'); cv.width=cv.height=2;
    gl=cv.getContext('webgl2',{alpha:false,antialias:false,depth:false,stencil:false,preserveDrawingBuffer:false});
    if(gl){
      build(); G.kind='webgl'; G.maxTex=gl.getParameter(gl.MAX_TEXTURE_SIZE); G.out=cv;
      cv.addEventListener('webglcontextlost',e=>{ e.preventDefault(); G.lost=true; });
      cv.addEventListener('webglcontextrestored',()=>{ try{ build(); G.lost=false; }catch(err){ G.kind='cpu'; } });
    }
  }catch(e){ console.warn('grain GL unavailable',e); G.kind='cpu'; }
  /* src: any canvas; returns a canvas holding src + grain (it may be reused by the next call: draw or encode it right away) */
  G.apply=function(src,gp){
    if(!gp||!(gp.amt>0)) return src;
    const W=src.width,H=src.height;
    if(G.kind==='webgl'&&!G.lost&&W<=G.maxTex&&H<=G.maxTex){
      try{
        if(cv.width!==W||cv.height!==H){ cv.width=W; cv.height=H; }
        gl.useProgram(P);
        gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D,tex);
        gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,true); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL,false); gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL,gl.NONE);
        gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,src);
        gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,false); gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL,gl.BROWSER_DEFAULT_WEBGL);
        gl.uniform1i(U.u_src,0); gl.uniform1f(U.u_grain,gp.amt); gl.uniform1f(U.u_cells,gp.cells); gl.uniform1f(U.u_chroma,gp.chroma); gl.uniform1f(U.u_aspect,W/H);
        gl.bindFramebuffer(gl.FRAMEBUFFER,null); gl.viewport(0,0,W,H); gl.drawArrays(gl.TRIANGLES,0,3);
        if(gl.getError()===gl.NO_ERROR) return cv;
      }catch(e){ console.warn('grain GL failed, using the CPU twin',e); }
    }
    return FL.grainCPU(src,W,H,gp);
  };
  /* tests: drop and bring back the context */
  G.loseTest=function(){ const x=gl&&gl.getExtension('WEBGL_lose_context'); if(x){ x.loseContext(); return true; } return false; };
  return G;
};
