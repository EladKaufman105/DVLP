/* DVLP - procedural effects: GLSL (light leak, dust and scratches) + deterministic seeds.
   Everything is measured in "short-edge units" (1.0 = the short edge of the output), so preview and export match. */
window.FL=window.FL||{};
FL.mulberry=function(a){return function(){a|=0;a=a+0x6D2B79F5|0;let t=Math.imul(a^a>>>15,1|a);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296;};};

/* light leak: 3 soft blobs + 1 streak hugging one edge. Returns uniforms {lb:[16], lw:[4], ls:[4]} (blob centres are in uv). */
FL.leakParams=function(seed){
  const r=FL.mulberry(((seed|0)*2654435761)^0x9e3779b9);
  const edge=Math.floor(r()*4);                       // 0 left, 1 right, 2 top, 3 bottom (uv y is up)
  const pt=(t,d)=>edge===0?[d,t]:edge===1?[1-d,t]:edge===2?[t,1-d]:[t,d];
  const lb=[],lw=[];
  let t=.12+r()*.4;
  const cs=[r()*.38,.3+r()*.4,.58+r()*.42];
  for(let i=0;i<3;i++){
    const p=pt(Math.min(.96,t),-.04+r()*.2);
    lb.push(p[0],p[1],.26+r()*.3,cs[i]); lw.push(.75+r()*.35);
    t+=.16+r()*.2;
  }
  const sp=pt(.25+r()*.5,.04+r()*.18);
  lb.push(sp[0],sp[1],.07+r()*.06,r()*.2); lw.push(.8+r()*.3);
  const base=[0,Math.PI,-Math.PI/2,Math.PI/2][edge];
  return {lb,lw,ls:[base+(r()-.5)*1.0,3.4+r()*2.6,0,0]};
};

FL.GLSL_FX=`
uniform float u_leak,u_dust,u_fxs; uniform vec2 u_out; uniform vec4 u_lb[4]; uniform vec4 u_lw; uniform vec4 u_ls;
vec3 lkPal(float c){ return c<.5 ? mix(vec3(1.,.72,.2),vec3(1.,.2,.1),c*2.) : mix(vec3(1.,.2,.1),vec3(.88,.07,.5),(c-.5)*2.); }
vec3 leakCol(vec2 q,float mn){
  vec3 acc=vec3(0.);
  float nz=vnoise(q*2.6+u_fxs*3.1);
  for(int i=0;i<4;i++){
    vec4 b=u_lb[i]; vec2 d=q-(b.xy-.5)*u_out/mn;
    d+=(vec2(vnoise(q*3.7+float(i)*5.3),vnoise(q*3.7+float(i)*5.3+31.))-.5)*b.z*.9;
    float f;
    if(i==3){ vec2 e=vec2(cos(u_ls.x),sin(u_ls.x)); float al=dot(d,e),ac=dot(d,vec2(-e.y,e.x)); f=exp(-(al*al)/(b.z*b.z*u_ls.y*u_ls.y)-(ac*ac)/(b.z*b.z)); }
    else f=exp(-dot(d,d)/(b.z*b.z));
    acc+=lkPal(b.w)*f*u_lw[i];
  }
  return acc*(.6+.8*nz);
}
float fxh(vec2 c,float k){ return hsh(c+vec2(k*131.,k*71.+u_fxs*257.)); }
float segd(vec2 p,vec2 a,vec2 b){ vec2 pa=p-a,ba=b-a; return length(pa-ba*clamp(dot(pa,ba)/dot(ba,ba),0.,1.)); }
float dustA(vec2 q,float px,float amt){
  float a=0.;
  // specks: 34 cells per short edge, a few per cell at most
  vec2 g=q*34.,ci=floor(g),f=fract(g);
  if(fxh(ci,1.)<.012+.075*amt){
    vec2 pos=.2+.6*vec2(fxh(ci,2.),fxh(ci,3.));
    float rr=(.0007+.0032*pow(fxh(ci,4.),2.))*34.;
    float an=fxh(ci,5.)*6.283,sq=.55+.45*fxh(ci,6.);
    vec2 d=f-pos; d=vec2(cos(an)*d.x+sin(an)*d.y,(-sin(an)*d.x+cos(an)*d.y)/sq);
    float pc=px*34.,rad=max(rr,pc*.6);
    float v=(1.-smoothstep(rad-pc*.7,rad+pc*.7,length(d)))*min(1.,(rr*rr)/(rad*rad));
    a=max(a,v*(.3+.7*fxh(ci,7.)));
  }
  // hairs: curved fibres, 6 cells per short edge
  vec2 c2=floor(q*6.);
  for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++){
    vec2 cc=c2+vec2(float(i),float(j));
    if(fxh(cc,11.)<.01+.11*amt){
      vec2 p0=(cc+.15+.7*vec2(fxh(cc,12.),fxh(cc,13.)))/6.;
      float an=fxh(cc,14.)*6.283,len=.025+.06*fxh(cc,15.),cur=(fxh(cc,16.)-.5)*1.8;
      vec2 e=vec2(cos(an),sin(an)),n=vec2(-e.y,e.x);
      float dm=1e9; vec2 pv=p0;
      for(int s=1;s<=5;s++){ float t=float(s)/5.; vec2 pn=p0+(e*t+n*cur*t*(1.-t)*.6)*len; dm=min(dm,segd(q,pv,pn)); pv=pn; }
      float w=.0006+.0004*fxh(cc,17.);
      a=max(a,(1.-smoothstep(w-px*.7,w+px*.7,dm))*(.25+.6*fxh(cc,18.)));
    }
  }
  // a few thin vertical scratches
  float hx=u_out.x/min(u_out.x,u_out.y),hy=u_out.y/min(u_out.x,u_out.y);
  for(int k=0;k<6;k++){
    float fk=float(k); if(fk>=1.+5.*amt) break;
    vec2 kc=vec2(fk,3.);
    float x0=(fxh(kc,21.)-.5)*hx, ya=(fxh(kc,22.)-.5)*hy, len=(.25+.7*fxh(kc,23.))*hy;
    float xw=x0+(vnoise(vec2(q.y*3.,fk*7.))-.5)*.004;
    float w=.0004+.0005*fxh(kc,24.);
    float along=smoothstep(ya,ya+.05,q.y)*(1.-smoothstep(ya+len-.05,ya+len,q.y));
    float brk=smoothstep(.3,.55,vnoise(vec2(q.y*26.,fk*9.+u_fxs)));
    a=max(a,(1.-smoothstep(w-px*.7,w+px*.7,abs(q.x-xw)))*along*brk*(.18+.4*fxh(kc,25.)));
  }
  return a;
}
`;
FL.GLSL_FX_APPLY=`
  if(u_leak>0.||u_dust>0.){
    float mn=min(u_out.x,u_out.y); vec2 q=(v_uv-.5)*u_out/mn;
    if(u_leak>0.){ vec3 L=leakCol(q,mn); if(u_mono>.5) L=vec3(dot(L,vec3(.2126,.7152,.0722))); g=1.-(1.-g)*(1.-clamp(L*u_leak*1.1,0.,1.)); }
    if(u_dust>0.){ g=mix(g,u_mono>.5?vec3(.95):vec3(.96,.94,.9),clamp(dustA(q,1./mn,u_dust),0.,1.)*.92); }
  }`;
