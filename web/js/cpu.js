/* DVLP - compatibility renderer (no WebGL2): same LUT maths on the CPU, with halation (same map and composite as the shader); no leak / dust. */
window.FL=window.FL||{};
/* halation map, same numbers as ensureHal in index.html: luminance (after the light controls) at a 256px long edge, soft threshold t0..t1 = (98.5th percentile clamped .62-.95) - .1 .. that, tight blur (sigma 3.3 px) in r, wide blur (sigma 10.5 px) in g */
FL.halMap=function(sc,prev,lp){
  const a=sc.width/sc.height, w=a>=1?256:Math.max(16,Math.round(256*a)), h=a>=1?Math.max(16,Math.round(256/a)):256;
  const c=document.createElement('canvas'); c.width=w; c.height=h; const x=c.getContext('2d',{willReadFrequently:true});
  x.imageSmoothingQuality='high'; x.drawImage(sc,0,0,w,h);
  const d=x.getImageData(0,0,w,h).data, n=w*h;
  const key=lp?JSON.stringify(lp):'n';
  let sig=0; for(let i=0;i<d.length;i+=3) sig=(sig*31+d[i]+1)%1000000007;   // same picture and light as last time: keep the blurred maps (the RAW canvas is redrawn in place)
  if(prev&&prev.sig===sig&&prev.key===key&&prev.w===w&&prev.h===h) return prev;
  const sm=(e0,e1,v)=>{const t=Math.max(0,Math.min(1,(v-e0)/(e1-e0)));return t*t*(3-2*t);};
  let A=new Float32Array(n),B=new Float32Array(n);
  const hist=new Uint32Array(256);
  for(let i=0;i<n;i++){
    let r=d[i*4]/255,g=d[i*4+1]/255,b=d[i*4+2]/255;
    if(lp){ const q=FL.lightRGB(r,g,b,lp); r=q[0]; g=q[1]; b=q[2]; }
    const l=.2126*r+.7152*g+.0722*b; A[i]=l; hist[Math.max(0,Math.min(255,Math.round(l*255)))]++;
  }
  let acc=0,pc=255; for(let i=255;i>=0;i--){ acc+=hist[i]; if(acc>=n*.015){ pc=i; break; } }
  const t1=Math.min(.95,Math.max(.62,pc/255)),t0=t1-.1;
  for(let i=0;i<n;i++) A[i]=sm(t0,t1,A[i]);
  const blur=(src,sig)=>{   // separable gaussian, clamp to edge
    const r=Math.ceil(sig*3),k=new Float32Array(2*r+1); let ks=0;
    for(let i=-r;i<=r;i++){k[i+r]=Math.exp(-i*i/(2*sig*sig));ks+=k[i+r];}
    for(let i=0;i<k.length;i++) k[i]/=ks;
    const t=new Float32Array(n),o=new Float32Array(n);
    for(let y=0;y<h;y++)for(let x2=0;x2<w;x2++){let s=0;for(let i=-r;i<=r;i++){const xx=Math.min(w-1,Math.max(0,x2+i));s+=k[i+r]*src[y*w+xx];}t[y*w+x2]=s;}
    for(let y=0;y<h;y++)for(let x2=0;x2<w;x2++){let s=0;for(let i=-r;i<=r;i++){const yy=Math.min(h-1,Math.max(0,y+i));s+=k[i+r]*t[yy*w+x2];}o[y*w+x2]=s;}
    return o;
  };
  const T=blur(A,3.3), W=blur(T,Math.sqrt(10.5*10.5-3.3*3.3));
  return {w,h,t:T,g:W,sig,key,t0,t1};
};
FL.makeCPU=function(NF,mono){   // mono[i] = film i is black & white
  const out=document.createElement('canvas'); const ctx=out.getContext('2d',{willReadFrequently:true});
  const data=new Array(NF*2).fill(null); /* [0..NF) film LUTs, [NF..2NF) Deep process strips (same layout as the GPU engine) */ let srcC=null; const halC=new WeakMap();
  return {kind:'cpu',fx:false,hal:true,det:false,out,cap:1000,maxTex:8192,
    setSource(c){srcC=c;},makeSource(c){return c;},freeSource(){},
    setLut(i,img){const c=document.createElement('canvas');c.width=1024;c.height=32;const x=c.getContext('2d',{willReadFrequently:true});x.drawImage(img,0,0);data[i]=x.getImageData(0,0,1024,32).data;},
    hasLut(i){return !!data[i];},
    /* p.tone = [kContrast, saturation, blackLift, warmR, warmG, warmB] (scanner + push/pull), same maths as the shader; grain is a separate pass (FL.grainCPU) */
    render(i,w,h,p,crop,hnd){
      const sc=hnd||srcC, MO=p.mono!==undefined?!!p.mono:!!(mono&&mono[i]);
      const li=(p.deep&&data[i+NF])?i+NF:i;   // Deep process: the spectral strip when this film has one and it is loaded
      if(!sc||!data[li]) return false;
      out.width=w;out.height=h;
      let sx=0,sy=0,sw=sc.width,sh=sc.height;
      if(crop&&crop.length!==6){sx=crop[2]*sw;sy=(1-crop[3]-crop[1])*sh;sw*=crop[0];sh*=crop[1];}
      ctx.imageSmoothingQuality='high';
      if(crop&&crop.length===6){   // general matrix: uv = M*(v-.5)+C (rotation, mirror, straighten); draw the source through the inverse affine
        const M=crop,W0=sc.width,H0=sc.height;
        // output pixel (x,y) -> source pixel: sx = W0*(M0*(x/w-.5)+M1*(.5-y/h)+Cx), sy = H0*(1-(M2*(x/w-.5)+M3*(.5-y/h)+Cy))
        const a=W0*M[0]/w, c2=-W0*M[1]/h, e=W0*(-M[0]/2+M[1]/2+M[4]);
        const b=-H0*M[2]/w, d2=H0*M[3]/h, f=H0*(1+M[2]/2-M[3]/2-M[5]);
        const det=a*d2-c2*b;
        if(Math.abs(det)>1e-12){
          ctx.setTransform(1,0,0,1,0,0); ctx.clearRect(0,0,w,h);
          ctx.setTransform(d2/det,-b/det,-c2/det,a/det,(c2*f-d2*e)/det,(b*e-a*f)/det);
          ctx.drawImage(sc,0,0); ctx.setTransform(1,0,0,1,0,0);
        }
      }else ctx.drawImage(sc,sx,sy,sw,sh,0,0,w,h);
      const im=ctx.getImageData(0,0,w,h),d=im.data,L=data[li],st=p.strength,T=p.tone||null,LP=p.light||null;
      const HA=p.hal>0?p.hal:0; let HM=null;
      if(HA){ HM=halC.get(sc); HM=FL.halMap(sc,HM,LP); halC.set(sc,HM); }
      // output pixel -> halation map coordinate (the shader's uv, y up): plain window, or uv = M*(v-.5)+C
      const mx=crop&&crop.length===6?crop:null, cw0=crop&&!mx?crop:null;
      const hs=(mp,u,v)=>{   // bilinear sample, u right, v up (texture rows run top-down)
        const fx=Math.max(0,Math.min(HM.w-1,u*HM.w-.5)), fy=Math.max(0,Math.min(HM.h-1,(1-v)*HM.h-.5));
        const x0=fx|0,y0=fy|0,x1=Math.min(HM.w-1,x0+1),y1=Math.min(HM.h-1,y0+1),ax=fx-x0,ay=fy-y0,W=HM.w;
        return (mp[y0*W+x0]*(1-ax)+mp[y0*W+x1]*ax)*(1-ay)+(mp[y1*W+x0]*(1-ax)+mp[y1*W+x1]*ax)*ay;
      };
      for(let y=0;y<h;y++){
        for(let x=0,k=y*w*4;x<w;x++,k+=4){
          let r=d[k]/255,g=d[k+1]/255,b=d[k+2]/255;
          if(LP){ const q=FL.lightRGB(r,g,b,LP); r=q[0]; g=q[1]; b=q[2]; }
          const fr=r*31,fg=g*31,fb=b*31;
          let r0=Math.min(fr|0,30),g0=Math.min(fg|0,30),b0=Math.min(fb|0,30);
          const tr=fr-r0,tg=fg-g0,tb=fb-b0;
          let o0=0,o1=0,o2=0;
          for(let db=0;db<2;db++){const wb=db?tb:1-tb;
            for(let dg=0;dg<2;dg++){const wg=dg?tg:1-tg;
              for(let dr=0;dr<2;dr++){const ww=wb*wg*(dr?tr:1-tr);const idx=((g0+dg)*1024+(b0+db)*32+r0+dr)*4;
                o0+=ww*L[idx];o1+=ww*L[idx+1];o2+=ww*L[idx+2];}}}
          let R=r+(o0/255-r)*st,G=g+(o1/255-g)*st,B=b+(o2/255-b)*st;
          if(T){
            const l=.2126*R+.7152*G+.0722*B; R=l+(R-l)*T[1]; G=l+(G-l)*T[1]; B=l+(B-l)*T[1];
            R=Math.max(0,Math.min(1,R)); G=Math.max(0,Math.min(1,G)); B=Math.max(0,Math.min(1,B));
            const k2=T[0]; R+=(R*R*(3-2*R)-R)*k2; G+=(G*G*(3-2*G)-G)*k2; B+=(B*B*(3-2*B)-B)*k2;
            const wm=(T[3]+T[4]+T[5])/3, w0=MO?wm:T[3], w1=MO?wm:T[4], w2=MO?wm:T[5];   // black & white: no warmth
            R=(R*w0+T[2]*(1-R)); G=(G*w1+T[2]*(1-G)); B=(B*w2+T[2]*(1-B));
          }
          if(HM){
            const vx=(x+.5)/w, vy=1-(y+.5)/h; let u=vx,v=vy;
            if(mx){ u=mx[0]*(vx-.5)+mx[1]*(vy-.5)+mx[4]; v=mx[2]*(vx-.5)+mx[3]*(vy-.5)+mx[5]; }
            else if(cw0){ u=cw0[2]+cw0[0]*vx; v=cw0[3]+cw0[1]*vy; }
            const ht=hs(HM.t,u,v),hw2=hs(HM.g,u,v);
            const q=Math.max(0,Math.min(1,(.2126*r+.7152*g+.0722*b-HM.t0)/(HM.t1-HM.t0))),lm=q*q*(3-2*q);
            const lg=Math.max(0,Math.min(1,.2126*R+.7152*G+.0722*B));
            const ed=(1-lm)*(1-lm)*Math.pow(1-lg,1.2)*Math.pow(HA,.7);
            if(MO){   // black & white film: a neutral glow, same as the shader
              const n=Math.min(.97,(.75*ht*2+.45*hw2*1.7)*ed); R=1-(1-R)*(1-n); G=1-(1-G)*(1-n); B=1-(1-B)*(1-n);
            }else{
              R=1-(1-R)*(1-Math.min(.97,(1*ht*2+.82*hw2*1.7)*ed));
              G=1-(1-G)*(1-Math.min(.97,(.38*ht*2+.16*hw2*1.7)*ed));
              B=1-(1-B)*(1-Math.min(.97,(.08*ht*2+.05*hw2*1.7)*ed));
            }
          }
          d[k]=Math.max(0,Math.min(255,R*255));d[k+1]=Math.max(0,Math.min(255,G*255));d[k+2]=Math.max(0,Math.min(255,B*255));
        }
      }
      ctx.putImageData(im,0,0);return true;
    }};
};
