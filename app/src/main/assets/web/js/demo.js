/* DVLP - the procedural sample scene (no photo is shipped): dusk over the sea, a city skyline with lights, a palm and a figure on the shore.
   Everything is drawn in code with a seeded generator, so it is identical on every device. 1500x1000. */
window.FL=window.FL||{};
FL.DEMO_W=1500; FL.DEMO_H=1000;
FL.makeDemo=function(){
  const W=FL.DEMO_W,H=FL.DEMO_H,c=document.createElement('canvas');c.width=W;c.height=H;const x=c.getContext('2d');
  const R=FL.mulberry(20261205),rr=(a,b)=>a+(b-a)*R();
  const HZ=540, SX=930;
  // sky
  let g=x.createLinearGradient(0,0,0,HZ);
  g.addColorStop(0,'#0c1a46');g.addColorStop(.28,'#35397f');g.addColorStop(.5,'#9b507f');g.addColorStop(.7,'#e5705e');g.addColorStop(.87,'#fba65b');g.addColorStop(1,'#ffdca5');
  x.fillStyle=g;x.fillRect(0,0,W,HZ);
  // a few early stars
  for(let i=0;i<46;i++){ const a=rr(.15,.55)*(1-0), sx=rr(0,W),sy=rr(0,HZ*.38); x.fillStyle='rgba(255,244,225,'+(a*(1-sy/(HZ*.4))).toFixed(2)+')'; x.beginPath(); x.arc(sx,sy,rr(.6,1.5),0,7); x.fill(); }
  // sun glow and disc (half sunk)
  let r=x.createRadialGradient(SX,HZ-16,0,SX,HZ-16,640);
  r.addColorStop(0,'rgba(255,240,196,.95)');r.addColorStop(.12,'rgba(255,205,128,.7)');r.addColorStop(.38,'rgba(255,150,92,.28)');r.addColorStop(1,'rgba(255,120,80,0)');
  x.fillStyle=r;x.fillRect(0,0,W,HZ);
  x.save();x.beginPath();x.rect(0,0,W,HZ);x.clip();
  x.fillStyle='#fff3d2';x.beginPath();x.arc(SX,HZ-14,58,0,7);x.fill();
  x.restore();
  // long thin clouds, lit from below
  const cloud=(cx,cy,sx,sy,a,col)=>{x.save();x.translate(cx,cy);x.scale(sx,sy);const q=x.createRadialGradient(0,0,0,0,0,60);q.addColorStop(0,col.replace('A',a));q.addColorStop(1,col.replace('A',0));x.fillStyle=q;x.beginPath();x.arc(0,0,60,0,7);x.fill();x.restore();};
  for(let i=0;i<9;i++) cloud(rr(0,W),rr(HZ*.18,HZ*.42),rr(5,11),rr(.35,.6),rr(.12,.26),'rgba(30,26,84,A)');
  for(let i=0;i<13;i++){ const cy=rr(HZ*.42,HZ*.93); cloud(rr(-100,W+100),cy,rr(5,12),rr(.25,.5),rr(.28,.55),cy>HZ*.7?'rgba(255,188,120,A)':'rgba(255,128,118,A)'); }
  // distant headland on the left
  x.fillStyle='rgba(58,40,84,.82)';x.beginPath();x.moveTo(0,HZ);x.lineTo(0,HZ-34);x.bezierCurveTo(120,HZ-46,240,HZ-30,360,HZ-14);x.bezierCurveTo(430,HZ-6,480,HZ-2,520,HZ);x.closePath();x.fill();
  // city skyline with lit windows
  const tips=[]; let bx=1010;
  while(bx<W+20){
    const bw=rr(22,58),bh=rr(26,66)+(R()<.22?rr(60,130):0),by=HZ-bh;
    x.fillStyle=R()<.5?'#241a45':'#1c1438';x.fillRect(bx,by,bw,bh+2);
    const cols=Math.max(1,Math.floor(bw/10)),rows=Math.floor(bh/13);
    for(let a=0;a<cols;a++)for(let b=0;b<rows;b++){ if(R()<.34){ x.fillStyle='rgba(255,'+Math.round(rr(190,225))+','+Math.round(rr(110,150))+','+rr(.55,.95).toFixed(2)+')'; x.fillRect(bx+4+a*10,by+6+b*13,4,6); } }
    if(R()<.3){ x.fillStyle='#1c1438'; x.fillRect(bx+bw/2-1,by-rr(12,32),2,40); }
    tips.push([bx+bw/2,by,R()<.3]);
    bx+=bw+rr(0,6);
  }
  // sea
  g=x.createLinearGradient(0,HZ,0,820);
  g.addColorStop(0,'#f4b27c');g.addColorStop(.12,'#c97587');g.addColorStop(.42,'#4a5388');g.addColorStop(1,'#15294c');
  x.fillStyle=g;x.fillRect(0,HZ,W,820-HZ);
  // gentle swell bands
  for(let i=0;i<70;i++){ const t=i/69,y=HZ+4+t*t*270,w=rr(120,420)*(.4+t),ox=rr(0,W); x.fillStyle='rgba(20,34,72,'+(.05+t*.12).toFixed(2)+')'; x.fillRect(ox-w/2,y,w,1+t*3); }
  // sun path on the water
  for(let i=0;i<64;i++){ const t=i/63,y=HZ+5+t*t*290,w=46+t*300+rr(0,60),a=.62-t*.4; x.fillStyle='rgba(255,226,160,'+Math.max(.06,a).toFixed(2)+')'; x.fillRect(SX-w/2+rr(-26,26),y,w,1.6+t*6); }
  // reflected city lights: short wobbling streaks under the skyline
  for(const t of tips){ if(t[0]<1000) continue; const n=Math.round(rr(2,4)); for(let k=0;k<n;k++){ const yy=HZ+8+k*rr(9,16),ww=rr(2,4); x.fillStyle='rgba(255,'+Math.round(rr(190,215))+',130,'+rr(.14,.34).toFixed(2)+')'; x.fillRect(t[0]-ww/2+rr(-3,3),yy,ww,rr(10,26)); } }
  // sailboat near the sun path
  x.fillStyle='#1b1233';x.beginPath();x.moveTo(1148,HZ+30);x.lineTo(1148,HZ-4);x.lineTo(1166,HZ+28);x.closePath();x.fill();
  x.beginPath();x.moveTo(1144,HZ+30);x.lineTo(1144,HZ+2);x.lineTo(1128,HZ+28);x.closePath();x.fill();
  x.fillRect(1124,HZ+30,48,4);
  // beach: wet sand that mirrors the sky, then dark dry sand
  g=x.createLinearGradient(0,810,0,H);
  g.addColorStop(0,'#c98a7a');g.addColorStop(.1,'#8d5b6c');g.addColorStop(.45,'#3a2a3e');g.addColorStop(1,'#120c18');
  x.fillStyle=g;
  x.beginPath();x.moveTo(0,H);x.lineTo(0,826);x.bezierCurveTo(300,804,640,846,980,816);x.bezierCurveTo(1200,798,1360,830,W,812);x.lineTo(W,H);x.closePath();x.fill();
  // foam line
  x.strokeStyle='rgba(255,226,214,.5)';x.lineWidth=3;x.beginPath();x.moveTo(0,828);x.bezierCurveTo(300,806,640,848,980,818);x.bezierCurveTo(1200,800,1360,832,W,814);x.stroke();
  x.strokeStyle='rgba(255,226,214,.22)';x.lineWidth=7;x.beginPath();x.moveTo(0,838);x.bezierCurveTo(300,818,640,858,980,830);x.bezierCurveTo(1200,812,1360,842,W,826);x.stroke();
  // sun glitter on the wet sand
  for(let i=0;i<24;i++){ const t=i/23,y=832+t*70,w=60+t*180; x.fillStyle='rgba(255,214,160,'+(.3-t*.24).toFixed(2)+')'; x.fillRect(SX-w/2+rr(-30,30),y,w,2); }
  // lights with bloom (screen)
  x.save();x.globalCompositeOperation='screen';
  for(const t of tips){ if(!t[2]) continue; const q=x.createRadialGradient(t[0],t[1],0,t[0],t[1],26);q.addColorStop(0,'rgba(255,90,70,.9)');q.addColorStop(1,'rgba(255,90,70,0)');x.fillStyle=q;x.fillRect(t[0]-26,t[1]-26,52,52); }
  const lamp=(lx,ly,s,col)=>{ const q=x.createRadialGradient(lx,ly,0,lx,ly,s);q.addColorStop(0,col+'.95)');q.addColorStop(.25,col+'.35)');q.addColorStop(1,col+'0)');x.fillStyle=q;x.fillRect(lx-s,ly-s,2*s,2*s); };
  lamp(1062,HZ-12,22,'rgba(255,214,140,');lamp(1330,HZ-30,26,'rgba(255,208,130,');lamp(1425,HZ-8,18,'rgba(255,224,160,');
  x.restore();
  const dark='#0a0610';
  // palm: leaning trunk and drooping fronds
  const bx0=262,by0=H+10,cx0=336,cy0=338;
  x.fillStyle=dark;x.beginPath();x.moveTo(bx0-20,by0);x.bezierCurveTo(bx0-6,720,cx0-60,520,cx0-9,cy0);x.lineTo(cx0+9,cy0+2);x.bezierCurveTo(cx0-34,540,bx0+32,730,bx0+22,by0);x.closePath();x.fill();
  for(let i=0;i<5;i++){ const t=.18+i*.17; const px=bx0+(cx0-bx0)*t+Math.sin(t*3.1)*-16, py=by0+(cy0-by0)*t; x.fillStyle='rgba(10,6,16,.9)'; x.fillRect(px-16,py,32,1.6); }
  const frond=(ang,len,droop,wd)=>{
    const pts=[],n=18;
    for(let k=0;k<=n;k++){ const t=k/n; pts.push([cx0+Math.cos(ang)*len*t, cy0+Math.sin(ang)*len*t*.55+droop*t*t*len]); }
    x.beginPath();
    for(let k=0;k<=n;k++){ const t=k/n,w=wd*Math.pow(Math.sin(Math.PI*Math.min(1,t*1.05)),.7)+.8; const p=pts[k],q=pts[Math.min(n,k+1)],o=pts[Math.max(0,k-1)]; const dx=q[0]-o[0],dy=q[1]-o[1],l=Math.hypot(dx,dy)||1; const nx=-dy/l,ny=dx/l; if(k===0) x.moveTo(p[0]+nx*w,p[1]+ny*w); else x.lineTo(p[0]+nx*w,p[1]+ny*w); }
    for(let k=n;k>=0;k--){ const t=k/n,w=wd*Math.pow(Math.sin(Math.PI*Math.min(1,t*1.05)),.7)+.8; const p=pts[k],q=pts[Math.min(n,k+1)],o=pts[Math.max(0,k-1)]; const dx=q[0]-o[0],dy=q[1]-o[1],l=Math.hypot(dx,dy)||1; const nx=-dy/l,ny=dx/l; x.lineTo(p[0]-nx*w,p[1]-ny*w); }
    x.closePath(); x.fillStyle=dark; x.fill();
    // leaflet teeth along the underside
    x.strokeStyle=dark; x.lineWidth=2;
    for(let k=3;k<n;k+=1){ const p=pts[k],t=k/n,l=wd*1.5*Math.sin(Math.PI*t); x.beginPath(); x.moveTo(p[0],p[1]); x.lineTo(p[0]+Math.sin(ang)*-4,p[1]+l*.9+6); x.stroke(); }
  };
  [[-2.95,300,.55,15],[-2.5,330,.5,17],[-2.05,300,.42,15],[-1.6,240,.3,12],[-1.1,300,.42,15],[-.65,330,.5,17],[-.2,300,.55,15],[.15,230,.6,12],[-3.3,200,.6,12],[2.95,200,.62,11]].forEach(a=>frond(a[0],a[1],a[2],a[3]));
  x.fillStyle=dark;x.beginPath();x.arc(cx0,cy0+8,14,0,7);x.fill();
  // figure on the shore, lit from behind by the sun
  const fx=700,fy=948,fs=1;
  const person=(ox,oy,col)=>{
    x.fillStyle=col;
    x.beginPath();x.ellipse(fx+ox,fy-208*fs+oy,19,23,0,0,7);x.fill();                                // head
    x.beginPath();x.moveTo(fx-17+ox,fy-182+oy);x.bezierCurveTo(fx-40+ox,fy-170+oy,fx-44+ox,fy-110+oy,fx-38+ox,fy-84+oy);x.lineTo(fx-24+ox,fy-84+oy);   // left arm + torso
    x.lineTo(fx-30+ox,fy-8+oy);x.lineTo(fx-10+ox,fy-8+oy);x.lineTo(fx-3+ox,fy-84+oy);x.lineTo(fx+4+ox,fy-8+oy);x.lineTo(fx+24+ox,fy-8+oy);x.lineTo(fx+26+ox,fy-92+oy);
    x.bezierCurveTo(fx+44+ox,fy-110+oy,fx+42+ox,fy-166+oy,fx+18+ox,fy-182+oy);x.closePath();x.fill();
    x.beginPath();x.moveTo(fx-30+ox,fy-8+oy);x.lineTo(fx-48+ox,fy+4+oy);x.lineTo(fx-8+ox,fy+4+oy);x.closePath();x.fill();    // feet
    x.beginPath();x.moveTo(fx+24+ox,fy-8+oy);x.lineTo(fx+46+ox,fy+4+oy);x.lineTo(fx+6+ox,fy+4+oy);x.closePath();x.fill();
  };
  person(5,-2,'rgba(255,170,104,.55)');
  person(0,0,dark);
  // small wind-blown hair strands
  x.strokeStyle=dark;x.lineWidth=3;x.lineCap='round';x.beginPath();x.moveTo(fx+14,fy-222);x.quadraticCurveTo(fx+34,fy-234,fx+46,fy-226);x.stroke();
  // foreground sand grain: a few dark pebbles
  for(let i=0;i<26;i++){ x.fillStyle='rgba(8,5,12,'+rr(.4,.9).toFixed(2)+')'; x.beginPath(); x.ellipse(rr(0,W),rr(900,H),rr(3,12),rr(2,5),0,0,7); x.fill(); }
  return c;
};
