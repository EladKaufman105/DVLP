/* DVLP - light + detail controls. They run on the source BEFORE the film LUT (the film is the last colour step, like scanning), on the GPU for preview and export alike.
   State lt = {ev (-200..200, 1/100 stop), ct, hi, sh, temp, tint, sat (-100..100)}; det = {sharp, dn (0..100)}.
   All neutral = nothing is added to the shader path (u_lon = 0): the picture is bit-identical to the pipeline without these controls. */
window.FL=window.FL||{};
FL.LT_DEF={ev:0,ct:0,hi:0,sh:0,temp:0,tint:0,sat:0};
FL.DET_DEF={sharp:0,dn:0};
FL.ltClean=function(o){ const r={}; o=o||{}; for(const k in FL.LT_DEF){ const v=Number(o[k]),lim=k==='ev'?200:100; r[k]=isFinite(v)?Math.max(-lim,Math.min(lim,Math.round(v))):0; } return r; };
FL.detClean=function(o){ const r={}; o=o||{}; for(const k in FL.DET_DEF){ const v=Number(o[k]); r[k]=isFinite(v)?Math.max(0,Math.min(100,Math.round(v))):0; } return r; };
FL.ltIsDef=lt=>!lt||Object.keys(FL.LT_DEF).every(k=>!lt[k]);
FL.detIsDef=d=>!d||(!d.sharp&&!d.dn);
/* shader params. rawMode: exposure, temperature, tint and the highlight recovery already live in the RAW develop pass, only their remainder is left here. Returns null when nothing is set. */
FL.lightParams=function(lt,rawMode){
  if(!lt) return null;
  const ev=rawMode?0:lt.ev/100, temp=rawMode?0:lt.temp, tint=rawMode?0:lt.tint, hi=rawMode?Math.max(0,lt.hi):lt.hi;
  if(!ev&&!lt.ct&&!hi&&!lt.sh&&!temp&&!tint&&!lt.sat) return null;
  return {v1:[ev,lt.ct/100,hi/100,lt.sh/100],v2:[temp,tint,lt.sat/100]};
};
FL.detailParams=function(d){ return d&&(d.sharp>0||d.dn>0)?{sh:d.sharp/100,dn:d.dn/100}:null; };

FL.GLSL_LIGHT=`
uniform float u_lon,u_dsh,u_ddn; uniform vec4 u_l1; uniform vec3 u_l2; uniform mat2 u_xm; uniform vec2 u_xc;
vec3 lightAdj(vec3 c){
  vec3 x=pow(max(c,vec3(0.)),vec3(2.2));
  x*=exp2(u_l1.x);
  vec3 w=vec3(exp(u_l2.x*.0042),exp(-u_l2.y*.0032),exp(-u_l2.x*.0042)); w/=dot(w,vec3(.2126,.7152,.0722)); x*=w;
  vec3 y=pow(clamp(x,0.,1.),vec3(1./2.2));
  float L=dot(y,vec3(.2126,.7152,.0722));
  float hw=smoothstep(.45,1.,L), sw=1.-smoothstep(0.,.55,L);
  y*=1.+u_l1.z*.45*hw;
  if(u_l1.w>0.) y+=(1.-y)*u_l1.w*.4*sw; else y+=y*u_l1.w*.55*sw;
  float k=u_l1.y;
  if(k>0.) y=mix(y,y*y*(3.-2.*y),k*.85); else y=.5+(y-.5)*(1.+.5*k);
  y=clamp(y,0.,1.);
  float Ls=dot(y,vec3(.2126,.7152,.0722));
  y=mix(vec3(Ls),y,1.+u_l2.z);
  return clamp(y,0.,1.);
}
// denoise (edge-aware: a bilateral over 12 taps) then unsharp mask (12 taps). Radii are fractions of the output's short edge, so the preview matches the export.
vec3 detailAdj(vec3 c,vec2 uv){
  float mn=min(u_out.x,u_out.y);
  if(u_ddn>0.){
    float rr=.0016*mn; vec3 acc=c; float ws=1.; float sg=mix(.035,.14,u_ddn); float is=1./(2.*sg*sg);
    for(int i=0;i<12;i++){
      float fi=float(i); float an=fi*2.39996323, rd=sqrt((fi+.5)/12.);
      vec2 o=vec2(cos(an),sin(an))*rd*rr/u_out;
      vec3 t=texture(u_src,uv+u_xm*o).rgb; vec3 dc=t-c;
      float wt=exp(-rd*rd*1.2)*exp(-dot(dc,dc)*is);
      acc+=t*wt; ws+=wt;
    }
    c=mix(c,acc/ws,min(1.,u_ddn*1.4));
  }
  if(u_dsh>0.){
    float rr=.0011*mn; vec3 acc=c;
    for(int i=0;i<12;i++){
      float fi=float(i); float an=fi*2.39996323, rd=sqrt((fi+.5)/12.);
      vec2 o=vec2(cos(an),sin(an))*rd*rr/u_out;
      acc+=texture(u_src,uv+u_xm*o).rgb;
    }
    c=clamp(c+(c-acc/13.)*u_dsh*2.6,0.,1.);
  }
  return c;
}
`;
/* JS twin of lightAdj (compatibility mode, no WebGL2). Sharpen and denoise are GPU only. rgb in 0..1. */
FL.lightRGB=function(r,g,b,P){
  const v1=P.v1,v2=P.v2,pw=Math.pow;
  let x=[pw(Math.max(r,0),2.2),pw(Math.max(g,0),2.2),pw(Math.max(b,0),2.2)];
  const e=Math.pow(2,v1[0]); x=[x[0]*e,x[1]*e,x[2]*e];
  let w=[Math.exp(v2[0]*.0042),Math.exp(-v2[1]*.0032),Math.exp(-v2[0]*.0042)]; const n=.2126*w[0]+.7152*w[1]+.0722*w[2];
  x=[x[0]*w[0]/n,x[1]*w[1]/n,x[2]*w[2]/n];
  let y=x.map(t=>pw(Math.min(1,Math.max(0,t)),1/2.2));
  const ss=(a,b2,t)=>{ t=Math.min(1,Math.max(0,(t-a)/(b2-a))); return t*t*(3-2*t); };
  const L=.2126*y[0]+.7152*y[1]+.0722*y[2], hw=ss(.45,1,L), sw=1-ss(0,.55,L);
  y=y.map(t=>t*(1+v1[2]*.45*hw));
  y=y.map(t=>v1[3]>0?t+(1-t)*v1[3]*.4*sw:t+t*v1[3]*.55*sw);
  const k=v1[1];
  y=y.map(t=>{ if(k>0){ const s=t*t*(3-2*t); return t+(s-t)*k*.85; } return .5+(t-.5)*(1+.5*k); });
  y=y.map(t=>Math.min(1,Math.max(0,t)));
  const Ls=.2126*y[0]+.7152*y[1]+.0722*y[2], sa=1+v2[2];
  return y.map(t=>Math.min(1,Math.max(0,Ls+(t-Ls)*sa)));
};
