/* DVLP - frames (35mm negative border, Polaroid, thin print), disposable-camera date stamp, EXIF date. All sizes relative to the photo. */
window.FL=window.FL||{};

FL.localDate=function(){const d=new Date(),p=n=>(n<10?'0':'')+n;return d.getFullYear()+'-'+p(d.getMonth()+1)+'-'+p(d.getDate());};

/* DateTimeOriginal from a JPEG (APP1) or a TIFF-based RAW (DNG, NEF, CR2, ARW...). buf = first few MB.
   exifDT returns {d:'YYYY-MM-DD',t:'HH:MM:SS'} or null; exifDate returns just the date string. */
FL.exifDate=function(buf){ const r=FL.exifDT(buf); return r?r.d:null; };
/* locates the TIFF block of a JPEG (APP1 Exif) or a TIFF-based RAW and returns small readers, or null */
FL.exifTiff=function(buf){
  try{
    const v=new DataView(buf); let tiff=-1;
    if(v.getUint16(0)===0xFFD8){
      let o=2;
      while(o+4<v.byteLength){
        if(v.getUint8(o)!==0xFF) break;
        const mk=v.getUint8(o+1),len=v.getUint16(o+2);
        if(mk===0xE1&&v.getUint32(o+4)===0x45786966){ tiff=o+10; break; }
        if(mk===0xDA) break;
        o+=2+len;
      }
    }else{ const a=v.getUint16(0); if(a===0x4949||a===0x4D4D) tiff=0; }
    if(tiff<0) return null;
    const le=v.getUint16(tiff)===0x4949, u16=p=>v.getUint16(p,le), u32=p=>v.getUint32(p,le);
    if(u16(tiff+2)!==42) return null;
    const find=(ifd,tag)=>{ const n=u16(ifd); for(let i=0;i<n&&i<400;i++){ const e=ifd+2+i*12; if(u16(e)===tag) return e; } return -1; };
    const str=(e,max)=>{ const cnt=u32(e+4),off=cnt>4?tiff+u32(e+8):e+8; let s=''; for(let i=0;i<cnt&&i<(max||24);i++){ const c=v.getUint8(off+i); if(!c) break; s+=String.fromCharCode(c); } return s; };
    const rat=e=>{ if(u16(e+2)!==5||u32(e+4)<1) return null; const o=tiff+u32(e+8),n=u32(o),d=u32(o+4); return d?[n,d]:null; };
    return {v,tiff,le,u16,u32,find,str,rat,ifd0:tiff+u32(tiff+4)};
  }catch(e){ return null; }
};
FL.exifDT=function(buf){
  try{
    const T=FL.exifTiff(buf); if(!T) return null;
    const {tiff,u32,find,str,ifd0}=T;
    let s='';
    const ex=find(ifd0,0x8769);
    if(ex>=0){ const exIfd=tiff+u32(ex+8); let e=find(exIfd,0x9003); if(e<0) e=find(exIfd,0x9004); if(e>=0) s=str(e); }
    if(!/^\d{4}:\d\d:\d\d/.test(s)){ const e=find(ifd0,0x0132); if(e>=0) s=str(e); }
    const m=/^(\d{4}):(\d\d):(\d\d)(?:[ T](\d\d):(\d\d):(\d\d))?/.exec(s);
    if(!m) return null;
    const y=+m[1],mo=+m[2],d=+m[3];
    if(y<1990||y>2100||mo<1||mo>12||d<1||d>31) return null;
    return {d:m[1]+'-'+m[2]+'-'+m[3],t:m[4]?(m[4]+':'+m[5]+':'+m[6]):'12:00:00'};
  }catch(e){ return null; }
};

/* ---- geometry: where the photo sits inside the framed canvas ---- */
FL.frameGeom=function(type,pw,ph){
  const s=Math.min(pw,ph);
  if(type==='print'){ const b=Math.round(s*.05); return {W:pw+2*b,H:ph+2*b,x:b,y:b,w:pw,h:ph}; }
  if(type==='polaroid'){ const m=Math.round(s*.06),bt=Math.round(s*.26); return {W:pw+2*m,H:ph+m+bt,x:m,y:m,w:pw,h:ph}; }
  if(type==='instax'){
    // Instax Mini: card 54x86 mm, picture 46x62 mm, 4 mm at the sides, 5 mm above (the thick strip is below). The photo is already cropped to 46:62 (or 62:46 turned on its side).
    const land=pw>ph,u=(land?pw/62:pw/46);
    return land?{W:Math.round(86*u),H:Math.round(54*u),x:Math.round(5*u),y:Math.round(4*u),w:pw,h:ph,u,land}:{W:Math.round(54*u),H:Math.round(86*u),x:Math.round(4*u),y:Math.round(5*u),w:pw,h:ph,u,land};
  }
  if(type==='neg35'||type==='pan'){   // pan = a 65:24 picture on 35 mm film: same geometry, the picture is just longer
    const land=pw>=ph,lp=Math.max(pw,ph),sh=Math.min(pw,ph),u=sh/24,band=Math.round(5.5*u),sp=Math.round(1.7*u);
    return land?{W:lp+2*sp,H:sh+2*band,x:sp,y:band,w:pw,h:ph,u,band,sp,land}:{W:sh+2*band,H:lp+2*sp,x:band,y:sp,w:pw,h:ph,u,band,sp,land};
  }
  return {W:pw,H:ph,x:0,y:0,w:pw,h:ph};
};

FL.edgeFont=px=>'500 '+px+'px "Barlow Condensed","Arial Narrow",sans-serif';

/* sprocket row + orange edge print along a horizontal strip of length lw, height lh (35 mm = lh, u = px per mm). Used by the editor frame and the strip maker. */
FL.drawSprockets=function(c,lw,lh,u,o){
  const holeC=o.hole||'#e6dfd0',pitch=4.75*u,hw=2.8*u,hh=2.0*u,r=.5*u,off=o.off||0;
  c.fillStyle=holeC;
  for(let x=-((pitch-(off%pitch))%pitch);x<lw+pitch;x+=pitch){
    for(const cy of [2.4*u,lh-2.4*u]){
      c.beginPath(); c.roundRect?c.roundRect(x,cy-hh/2,hw,hh,r):c.rect(x,cy-hh/2,hw,hh); c.fill();
    }
  }
};
FL.edgeText=function(c,txt,x,y,px,color,align,glow){
  c.save(); c.font=FL.edgeFont(px); c.textAlign=align||'left'; c.textBaseline='middle'; c.fillStyle=color;
  if(glow){ c.shadowColor=color; c.shadowBlur=px*.35; }
  try{ c.letterSpacing=(px*.08)+'px'; }catch(e){}
  c.fillText(txt,x,y); c.restore();
};

/* draws the frame's background and decoration; the photo is then drawn at geom.x,y,w,h */
FL.drawFrame=function(c,type,g,o){
  o=o||{};
  if(type==='print'){ c.fillStyle='#f5f2ea'; c.fillRect(0,0,g.W,g.H); c.strokeStyle='rgba(0,0,0,.14)'; c.lineWidth=Math.max(1,g.W/900); c.strokeRect(g.x-.5,g.y-.5,g.w+1,g.h+1); return; }
  if(type==='polaroid'){
    const gr=c.createLinearGradient(0,0,0,g.H); gr.addColorStop(0,'#f7f3e8'); gr.addColorStop(1,'#efe9d9');
    c.fillStyle=gr; c.fillRect(0,0,g.W,g.H);
    const vg=c.createRadialGradient(g.W/2,g.H/2,Math.min(g.W,g.H)*.35,g.W/2,g.H/2,Math.max(g.W,g.H)*.75); vg.addColorStop(0,'rgba(120,100,60,0)'); vg.addColorStop(1,'rgba(120,100,60,.06)');
    c.fillStyle=vg; c.fillRect(0,0,g.W,g.H);
    c.fillStyle='rgba(60,45,25,.05)'; c.fillRect(0,g.H-Math.max(2,g.H*.004),g.W,Math.max(2,g.H*.004));
    const lw=Math.max(1,g.W/800);
    c.strokeStyle='rgba(255,255,255,.35)'; c.lineWidth=lw; c.strokeRect(g.x-1.5*lw,g.y-1.5*lw,g.w+3*lw,g.h+3*lw);
    c.strokeStyle='rgba(60,45,25,.28)'; c.lineWidth=lw; c.strokeRect(g.x-.5,g.y-.5,g.w+1,g.h+1);
    return;
  }
  if(type==='instax'){
    const gr=c.createLinearGradient(0,0,g.W,g.H); gr.addColorStop(0,'#fbf9f3'); gr.addColorStop(1,'#f3f0e6');
    c.fillStyle=gr; c.fillRect(0,0,g.W,g.H);
    const lw=Math.max(1,g.W/700);
    c.strokeStyle='rgba(60,50,35,.22)'; c.lineWidth=lw; c.strokeRect(g.x-.5,g.y-.5,g.w+1,g.h+1);
    c.strokeStyle='rgba(120,110,90,.18)'; c.lineWidth=lw; c.strokeRect(lw*.5,lw*.5,g.W-lw,g.H-lw);
    return;
  }
  if(type==='neg35'||type==='pan'){
    c.save();
    if(!g.land){ c.translate(g.W,0); c.rotate(Math.PI/2); }
    const lw=g.land?g.W:g.H,lh=g.land?g.H:g.W,u=g.u;
    // base follows the film: colour negative = orange edge print; B&W and everything else = neutral, no orange
    const orange=!o.base||o.base==='orange';
    c.fillStyle='#0b0908'; c.fillRect(0,0,lw,lh);
    FL.drawSprockets(c,lw,lh,u,{off:g.sp+.4*u,hole:orange?'#e6dfd0':'#dcdcd8'});
    const pan=type==='pan',nm=pan?'DVLP PAN 400':(o.name||'').toUpperCase(),col=orange?'#f08a30':'#d6d6d2',px=1.55*u,top=4.45*u,bot=lh-4.45*u;
    const gl=orange;
    FL.edgeText(c,'\u25B8 '+(o.num||7),g.sp+.8*u,top,px,col,'left',gl);
    FL.edgeText(c,nm,lw/2,top,px,col,'center',gl);
    FL.edgeText(c,(o.num||7)+'A',g.sp+.8*u,bot,px,col,'left',gl);
    FL.edgeText(c,nm,lw/2,bot,px,col,'center',gl);
    FL.edgeText(c,'\u25B8 '+(o.num||7)+'A',lw-g.sp-.8*u,bot,px,col,'right',gl);
    if(pan) FL.edgeText(c,(o.num||7)+1+'',lw-g.sp-.8*u,top,px,col,'right',gl);   // a long frame: one more number on the top edge
    c.restore();
    return;
  }
};

/* ---- disposable-camera date stamp in orange seven-segment digits with a little bleed.
   Formats: 'il' 05.12.26 (day.month.year, the Israeli order; default), 'classic' '26 12 05 (as printed by 90s point-and-shoots), 'us' 12 05 '26 ---- */
FL.DATE_FMTS=['il','classic','us'];
FL.dateText=function(iso,fmt){
  const m=/^(\d{4})-(\d\d)-(\d\d)/.exec(iso||''); if(!m) return '';
  const y=m[1].slice(2);
  return fmt==='classic'?"'"+y+' '+m[2]+' '+m[3]:fmt==='us'?m[2]+' '+m[3]+" '"+y:m[3]+'.'+m[2]+'.'+y;
};
FL.SEG={0:'abcdef',1:'bc',2:'abdeg',3:'abcdg',4:'bcfg',5:'acdfg',6:'acdefg',7:'abc',8:'abcdefg',9:'abcdfg'};
FL.drawDate=function(c,rect,iso,fmt){
  const txt=FL.dateText(iso,fmt); if(!txt) return;
  const s=Math.min(rect.w,rect.h),dh=s*.052,dw=dh*.56,t=dh*.15,gap=dh*.3,sp=dh*.5,ap=dh*.42,dotw=dh*.22;
  const adv=ch=>ch==="'"?ap:ch===' '?sp:ch==='.'?dotw+gap:dw+gap;
  let total=0; for(const ch of txt) total+=adv(ch); total-=gap;
  const x0=rect.x+rect.w-s*.05-total, y0=rect.y+rect.h-s*.05-dh;
  const bars=(ch,x,y)=>{
    const on=FL.SEG[ch]||''; const h2=dh/2;
    const L={a:[x+t*.3,y+t/2,x+dw-t*.3,y+t/2],g:[x+t*.3,y+h2,x+dw-t*.3,y+h2],d:[x+t*.3,y+dh-t/2,x+dw-t*.3,y+dh-t/2],
      f:[x+t/2,y+t*.3,x+t/2,y+h2-t*.3],b:[x+dw-t/2,y+t*.3,x+dw-t/2,y+h2-t*.3],e:[x+t/2,y+h2+t*.3,x+t/2,y+dh-t*.3],c:[x+dw-t/2,y+h2+t*.3,x+dw-t/2,y+dh-t*.3]};
    for(const k of on){ const q=L[k]; c.moveTo(q[0],q[1]); c.lineTo(q[2],q[3]); }
  };
  const pass=(blur,alpha,lw,shadow,comp)=>{
    c.save();
    c.translate(x0,y0); c.transform(1,0,-.12,1,dh*.06,0); c.translate(-x0,-y0);   // slight italic lean
    c.globalAlpha=alpha; c.strokeStyle='#f2762a'; c.lineCap='round'; c.lineWidth=lw;
    if(comp) c.globalCompositeOperation=comp;
    c.shadowColor=shadow; c.shadowBlur=blur;
    c.beginPath(); let x=x0;
    for(const ch of txt){
      if(ch==="'"){ c.moveTo(x+ap*.5,y0+t*.2); c.lineTo(x+ap*.2,y0+dh*.28); }
      else if(ch==='.'){ c.moveTo(x+dotw/2,y0+dh-t/2); c.lineTo(x+dotw/2+.01,y0+dh-t/2); }
      else if(ch!==' ') bars(ch,x,y0);
      x+=adv(ch);
    }
    c.stroke(); c.restore();
  };
  pass(dh*.5,.5,t*1.4,'rgba(255,80,10,.55)','screen');   // bleed: brightens, does not paint over grain
  pass(dh*.2,.8,t*.9,'rgba(255,80,10,.45)');             // soft glow
  pass(0,.88,t*.7,'rgba(0,0,0,0)');                      // core: slightly desaturated red-orange, not neon
};

/* frame + photo (GL output canvas at photo size) + date stamp, drawn onto ctx c. g = FL.frameGeom(...) for the photo size. */
FL.composeOnto=function(c,photo,type,g,o){
  o=o||{};
  c.setTransform(1,0,0,1,0,0); c.clearRect(0,0,g.W,g.H);
  FL.drawFrame(c,type,g,o);
  c.drawImage(photo,g.x,g.y,g.w,g.h);
  if(o.date) FL.drawDate(c,{x:g.x,y:g.y,w:g.w,h:g.h},o.date,o.dfmt);
};
/* final picture = frame + photo (GL output canvas at photo size) + date stamp. Returns a new canvas, or the photo itself when nothing is added. */
FL.compose=function(photo,type,o){
  o=o||{};
  if(type==='none'&&!o.date) return photo;
  const g=FL.frameGeom(type,photo.width,photo.height);
  const cv=o.into||document.createElement('canvas'); if(cv.width!==g.W||cv.height!==g.H){ cv.width=g.W; cv.height=g.H; }
  FL.composeOnto(cv.getContext('2d'),photo,type,g,o);
  return cv;
};
