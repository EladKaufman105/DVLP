/* DVLP - compatibility renderer (no WebGL2): same LUT maths on the CPU, no halation / leak / dust. */
window.FL=window.FL||{};
FL.makeCPU=function(NF){
  const out=document.createElement('canvas'); const ctx=out.getContext('2d',{willReadFrequently:true});
  const data=new Array(NF).fill(null); let srcC=null;
  return {kind:'cpu',fx:false,det:false,out,cap:1000,maxTex:8192,
    setSource(c){srcC=c;},makeSource(c){return c;},freeSource(){},
    setLut(i,img){const c=document.createElement('canvas');c.width=1024;c.height=32;const x=c.getContext('2d',{willReadFrequently:true});x.drawImage(img,0,0);data[i]=x.getImageData(0,0,1024,32).data;},
    hasLut(i){return !!data[i];},
    /* p.tone = [kContrast, saturation, blackLift, warmR, warmG, warmB] (scanner + push/pull), same maths as the shader; grain is a separate pass (FL.grainCPU) */
    render(i,w,h,p,crop,hnd){
      const sc=hnd||srcC;
      if(!sc||!data[i]) return false;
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
      const im=ctx.getImageData(0,0,w,h),d=im.data,L=data[i],st=p.strength,T=p.tone||null,LP=p.light||null;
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
            R=(R*T[3]+T[2]*(1-R)); G=(G*T[4]+T[2]*(1-G)); B=(B*T[5]+T[2]*(1-B));
          }
          d[k]=Math.max(0,Math.min(255,R*255));d[k+1]=Math.max(0,Math.min(255,G*255));d[k+2]=Math.max(0,Math.min(255,B*255));
        }
      }
      ctx.putImageData(im,0,0);return true;
    }};
};
