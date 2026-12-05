/* DVLP - the procedural sample portrait (no photo is shipped). */
window.FL=window.FL||{};
FL.makeDemo=function(){
  const W=1200,H=1500,c=document.createElement('canvas');c.width=W;c.height=H;const x=c.getContext('2d');
  const HZ=860;
  let g=x.createLinearGradient(0,0,0,HZ);
  g.addColorStop(0,'#17284f');g.addColorStop(.35,'#6a4f86');g.addColorStop(.62,'#d9687a');g.addColorStop(.82,'#f59a52');g.addColorStop(1,'#ffd48c');
  x.fillStyle=g;x.fillRect(0,0,W,HZ);
  // sun glow + disc
  let r=x.createRadialGradient(780,HZ-10,0,780,HZ-10,520);r.addColorStop(0,'rgba(255,238,190,.95)');r.addColorStop(.25,'rgba(255,190,110,.55)');r.addColorStop(1,'rgba(255,150,80,0)');
  x.fillStyle=r;x.fillRect(0,0,W,HZ);
  x.fillStyle='#fff6d8';x.beginPath();x.arc(780,HZ-8,62,0,7);x.fill();
  // clouds
  const cloud=(cx,cy,sx,a,col)=>{x.save();x.translate(cx,cy);x.scale(sx,1);const q=x.createRadialGradient(0,0,0,0,0,60);q.addColorStop(0,col.replace('A',a));q.addColorStop(1,col.replace('A',0));x.fillStyle=q;x.beginPath();x.arc(0,0,60,0,7);x.fill();x.restore();};
  [[200,420,5,.5],[420,330,6,.4],[900,300,6,.5],[1020,520,5,.55],[250,640,7,.5],[560,700,6,.45],[980,700,7,.5]].forEach(a=>cloud(a[0],a[1],a[2],a[3],'rgba(255,170,150,A)'));
  [[640,230,5,.25],[120,230,4,.25]].forEach(a=>cloud(a[0],a[1],a[2],a[3],'rgba(40,30,80,A)'));
  // sea
  g=x.createLinearGradient(0,HZ,0,1290);g.addColorStop(0,'#f2a56e');g.addColorStop(.25,'#9a6a7a');g.addColorStop(.6,'#2f5f7e');g.addColorStop(1,'#143a52');
  x.fillStyle=g;x.fillRect(0,HZ,W,1290-HZ);
  for(let i=0;i<46;i++){const t=i/45,y=HZ+6+t*t*400,w=40+t*300+((i*37)%50),a=.55-t*.38;
    x.fillStyle='rgba(255,225,160,'+a.toFixed(2)+')';x.fillRect(780-w/2+((i*53)%40)-20,y,w,2+t*5);}
  // figure: neck, shirt, head
  x.fillStyle='#b97c5b';x.fillRect(540,760,120,170);
  g=x.createLinearGradient(250,0,950,0);g.addColorStop(0,'#cfc6b6');g.addColorStop(.6,'#f1e9db');g.addColorStop(1,'#ffe3b8');
  x.fillStyle=g;x.beginPath();x.moveTo(230,1300);x.bezierCurveTo(240,1050,380,935,600,915);x.bezierCurveTo(820,935,960,1050,970,1300);x.closePath();x.fill();
  x.fillStyle='#b27455';x.beginPath();x.moveTo(520,918);x.quadraticCurveTo(600,1010,680,918);x.quadraticCurveTo(600,940,520,918);x.fill();
  r=x.createRadialGradient(660,610,20,600,650,230);r.addColorStop(0,'#f0bd98');r.addColorStop(.6,'#d9a07c');r.addColorStop(1,'#a8694b');
  x.fillStyle='#2a1810';x.beginPath();x.ellipse(600,600,150,185,0,0,7);x.fill();
  x.fillStyle=r;x.beginPath();x.ellipse(600,650,122,150,0,0,7);x.fill();
  x.fillStyle='#2a1810';x.beginPath();x.moveTo(470,610);x.bezierCurveTo(480,470,720,470,735,610);x.bezierCurveTo(700,545,520,545,470,610);x.fill();
  x.fillStyle='#e2ad8a';x.beginPath();x.ellipse(478,660,16,32,0,0,7);x.ellipse(722,660,16,32,0,0,7);x.fill();
  x.fillStyle='#2a1810';x.beginPath();x.ellipse(555,650,15,8,0,0,7);x.ellipse(645,650,15,8,0,0,7);x.fill();
  x.strokeStyle='#3a2216';x.lineWidth=7;x.lineCap='round';x.beginPath();x.moveTo(525,615);x.quadraticCurveTo(555,603,582,613);x.moveTo(618,613);x.quadraticCurveTo(645,603,675,615);x.stroke();
  x.strokeStyle='rgba(120,70,48,.55)';x.lineWidth=5;x.beginPath();x.moveTo(600,660);x.quadraticCurveTo(588,705,608,712);x.stroke();
  x.fillStyle='#b5584f';x.beginPath();x.ellipse(600,753,32,10,0,0,7);x.fill();x.fillStyle='#8f3f3b';x.fillRect(570,751,60,2.5);
  // colour-checker band
  x.fillStyle='#15120f';x.fillRect(0,1290,W,210);
  const cc=['#735244','#c29682','#627a9d','#576c43','#8580b1','#67bdaa','#d67e2c','#505ba6','#c15a63','#5e3c6c','#9dbc40','#e0a32e'];
  cc.forEach((col,i)=>{x.fillStyle=col;x.fillRect(46+i*93,1312,85,85);});
  for(let i=0;i<12;i++){const v=Math.round(i/11*255);x.fillStyle='rgb('+v+','+v+','+v+')';x.fillRect(46+i*93,1410,85,62);}
  return c;
};
