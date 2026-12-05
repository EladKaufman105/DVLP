/* DVLP - compatibility renderer (no WebGL2): same LUT maths on the CPU, no halation / leak / dust. */
window.FL=window.FL||{};
FL.makeCPU=function(NF,GRAIN_CELLS,aspectOf){
  const out=document.createElement('canvas'); const ctx=out.getContext('2d',{willReadFrequently:true});
  const data=new Array(NF).fill(null); let srcC=null;
  const pcg=v=>{let s=(Math.imul(v>>>0,747796405)+2891336653)>>>0;const w=Math.imul(((s>>>((s>>>28)+4))^s)>>>0,277803737)>>>0;return ((w>>>22)^w)>>>0;};
  const hsh=(x,y)=>pcg((Math.imul(x>>>0,1973)+pcg((y+9277)>>>0))>>>0)/4294967295;
  const vn=(px,py)=>{const ix=Math.floor(px),iy=Math.floor(py);let fx=px-ix,fy=py-iy;fx=fx*fx*(3-2*fx);fy=fy*fy*(3-2*fy);
    const a=hsh(ix,iy),b=hsh(ix+1,iy),c=hsh(ix,iy+1),d=hsh(ix+1,iy+1);return (a+(b-a)*fx)*(1-fy)+(c+(d-c)*fx)*fy;};
  return {kind:'cpu',fx:false,out,cap:1000,maxTex:8192,
    setSource(c){srcC=c;},makeSource(c){return c;},freeSource(){},
    setLut(i,img){const c=document.createElement('canvas');c.width=1024;c.height=32;const x=c.getContext('2d',{willReadFrequently:true});x.drawImage(img,0,0);data[i]=x.getImageData(0,0,1024,32).data;},
    hasLut(i){return !!data[i];},
    render(i,w,h,p,crop,hnd){
      const sc=hnd||srcC;
      if(!sc||!data[i]) return false;
      out.width=w;out.height=h;
      let sx=0,sy=0,sw=sc.width,sh=sc.height;
      if(crop){sx=crop[2]*sw;sy=(1-crop[3]-crop[1])*sh;sw*=crop[0];sh*=crop[1];}
      ctx.imageSmoothingQuality='high';ctx.drawImage(sc,sx,sy,sw,sh,0,0,w,h);
      const im=ctx.getImageData(0,0,w,h),d=im.data,L=data[i],st=p.strength,gr=p.grain;
      const asp=p.aspect||aspectOf(),kx=Math.max(asp,1)*GRAIN_CELLS,ky=Math.max(1/asp,1)*GRAIN_CELLS;
      for(let y=0;y<h;y++){
        for(let x=0,k=y*w*4;x<w;x++,k+=4){
          const r=d[k]/255,g=d[k+1]/255,b=d[k+2]/255;
          const fr=r*31,fg=g*31,fb=b*31;
          let r0=Math.min(fr|0,30),g0=Math.min(fg|0,30),b0=Math.min(fb|0,30);
          const tr=fr-r0,tg=fg-g0,tb=fb-b0;
          let o0=0,o1=0,o2=0;
          for(let db=0;db<2;db++){const wb=db?tb:1-tb;
            for(let dg=0;dg<2;dg++){const wg=dg?tg:1-tg;
              for(let dr=0;dr<2;dr++){const ww=wb*wg*(dr?tr:1-tr);const idx=((g0+dg)*1024+(b0+db)*32+r0+dr)*4;
                o0+=ww*L[idx];o1+=ww*L[idx+1];o2+=ww*L[idx+2];}}}
          let R=r+(o0/255-r)*st,G=g+(o1/255-g)*st,B=b+(o2/255-b)*st;
          if(gr>0){const px=(x+.5)/w*kx,py=(1-(y+.5)/h)*ky;
            const n=(vn(px,py)+vn(px*2.03+17,py*2.03+17))*.5-.5;const l=.2126*R+.7152*G+.0722*B;const q=2*l-1;
            const a=n*gr*.7*(.35+.65*(1-q*q));R+=a;G+=a;B+=a;}
          d[k]=R*255;d[k+1]=G*255;d[k+2]=B*255;
        }
      }
      ctx.putImageData(im,0,0);return true;
    }};
};
