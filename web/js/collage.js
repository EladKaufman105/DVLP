/* DVLP - collages in the same world as the prints: a contact sheet with grease-pencil marks, instant prints scattered on a table, a clean grid of bordered prints, and a postcard.
   layout(tpl,n,W,H) -> {cells:[{x,y,w,h,ar,rot,...}],...} (cell = the card/frame rect to tap; ar = aspect of the photo inside, for panning its crop);
   draw(ctx,W,H,tpl,L,o,photo) paints everything; photo(i,w,h) must return a canvas holding photo i, already through the film, at exactly w x h.
   Everything is relative to the short edge of the canvas, so the preview and the export are the same picture. */
window.FL=window.FL||{};
FL.collage={
  TPLS:['contact','polaroid','prints','postcard'],
  SIZES:{'45':[2160,2700],'11':[2160,2160],'916':[1620,2880]},
  BGS:['dark','paper','light'],
  INK:{dark:'#a99d8c',paper:'#5b5144',light:'#4a5560'},
  maxFor(tpl){ return tpl==='postcard'?3:9; },
  /* ---- backgrounds ---- */
  _noise:{},
  noiseTile(kind){
    const T=FL.collage._noise; if(T[kind]) return T[kind];
    const n=256,c=document.createElement('canvas'); c.width=c.height=n; const x=c.getContext('2d'),im=x.createImageData(n,n),d=im.data,R=FL.mulberry(kind==='dark'?11:kind==='paper'?23:37);
    for(let i=0;i<d.length;i+=4){ const v=R(),dark=kind==='dark'; const k=dark?(v>.5?255:0):(v>.5?255:20); d[i]=d[i+1]=d[i+2]=k; d[i+3]=Math.round(R()*(dark?18:kind==='paper'?16:7)); }
    x.putImageData(im,0,0); return T[kind]=c;
  },
  bg(c,W,H,kind){
    const m=Math.max(W,H); let g;
    if(kind==='paper'){
      g=c.createLinearGradient(0,0,W,H); g.addColorStop(0,'#ebe4d3'); g.addColorStop(1,'#ddd4bf'); c.fillStyle=g; c.fillRect(0,0,W,H);
      const v=c.createRadialGradient(W/2,H/2,m*.3,W/2,H/2,m*.85); v.addColorStop(0,'rgba(120,95,50,0)'); v.addColorStop(1,'rgba(120,95,50,.16)'); c.fillStyle=v; c.fillRect(0,0,W,H);
    }else if(kind==='light'){
      g=c.createRadialGradient(W/2,H*.45,0,W/2,H*.45,m*.75); g.addColorStop(0,'#f8fbfd'); g.addColorStop(.6,'#e3eaf0'); g.addColorStop(1,'#bcc8d2'); c.fillStyle=g; c.fillRect(0,0,W,H);
    }else{
      g=c.createLinearGradient(0,0,0,H); g.addColorStop(0,'#1d1814'); g.addColorStop(1,'#0e0b09'); c.fillStyle=g; c.fillRect(0,0,W,H);
      const R=FL.mulberry(5); c.save();
      for(let i=0;i<46;i++){ const y=R()*H; c.globalAlpha=.025+R()*.03; c.fillStyle=R()<.5?'#000':'#6a5848'; c.fillRect(0,y,W,1+R()*H*.004); }
      c.restore();
      const v=c.createRadialGradient(W/2,H/2,m*.25,W/2,H/2,m*.8); v.addColorStop(0,'rgba(255,190,130,.07)'); v.addColorStop(1,'rgba(0,0,0,.4)'); c.fillStyle=v; c.fillRect(0,0,W,H);
    }
    const p=c.createPattern(FL.collage.noiseTile(kind),'repeat'); c.save(); c.globalAlpha=1; c.fillStyle=p; c.fillRect(0,0,W,H); c.restore();
  },
  /* ---- grids: the best cols x rows for n cards of aspect ar (w/h) inside a box ---- */
  bestGrid(n,bw,bh,ar){
    let best=null;
    for(let cols=1;cols<=n;cols++){
      const rows=Math.ceil(n/cols), cw=Math.min(bw/cols,bh/rows*ar), ch=cw/ar, area=cw*ch;
      if(!best||area>best.area+1) best={cols,rows,cw,ch,area};
    }
    return best;
  },
  /* the rows of a grid: how many cards in each (last one may be short and is centred) */
  rowsOf(n,cols){ const o=[]; for(let i=0;i<n;i+=cols) o.push(Math.min(cols,n-i)); return o; },
  cardSize(type,cw){   // an instant-film card of width cw: the frame geometry at real pixel size
    if(type==='instax'){ const u=cw/54,pw=Math.round(46*u),ph=Math.round(62*u),g=FL.frameGeom('instax',pw,ph); return {g,pw,ph}; }
    const pw=Math.round(cw/1.12),g=FL.frameGeom('polaroid',pw,pw); return {g,pw,ph:pw};
  },
  /* ---- layout ---- */
  layout(tpl,n,W,H,o){
    o=o||{}; const sh=Math.min(W,H),F=FL.collage; n=Math.max(1,Math.min(F.maxFor(tpl),n)); const R=FL.mulberry(97);
    if(tpl==='contact'){
      const m=Math.round(sh*.06),top=Math.round(H*.1),bot=Math.round(H*.05),availW=W-2*m,availH=H-top-bot;
      const per=n<=3?n:n===4?2:3,rows=F.rowsOf(n,per),nr=rows.length;
      const s=Math.min(availW/FL.social.stripLen(per),availH/(35*nr+3.5*(nr-1)));
      const gapY=3.5*s,totH=nr*35*s+(nr-1)*gapY,y0=top+Math.round((availH-totH)/2),strips=[],cells=[]; let idx=0;
      rows.forEach((k,r)=>{
        const g=FL.stripGeom('neg',k,{s}),x=Math.round((W-g.W)/2),y=Math.round(y0+r*(35*s+gapY));
        strips.push({x,y,g,k,first:idx});
        g.cells.forEach((cl,j)=>cells.push({x:x+cl.x,y:y+cl.y,w:cl.w,h:cl.h,ar:cl.w/cl.h,rot:0,i:idx+j,s}));
        idx+=k;
      });
      return {tpl,W,H,cells,strips,s,top,bot,m};
    }
    if(tpl==='polaroid'){
      const type=o.cardType==='instax'?'instax':'polaroid',cs=F.cardSize(type,1000),ar=cs.g.W/cs.g.H;
      const bw=W*.9,bh=H*.88,gr=F.bestGrid(n,bw/.94,bh/.94,ar),cw=Math.round(gr.cw*.94),ch=Math.round(cw/ar),rows=F.rowsOf(n,gr.cols),nr=rows.length;
      const cellW=bw/gr.cols,cellH=bh/nr,cells=[]; let idx=0;
      rows.forEach((k,r)=>{
        for(let j=0;j<k;j++){
          const cx=W/2+(j-(k-1)/2)*cellW+(R()-.5)*cw*.07,cy=H/2+(r-(nr-1)/2)*cellH+(R()-.5)*ch*.05;
          const rot=(R()<.5?-1:1)*(.025+R()*.1),csz=F.cardSize(type,cw);
          cells.push({x:cx-cw/2,y:cy-ch/2,w:cw,h:ch,cx,cy,rot,ar:csz.pw/csz.ph,pw:csz.pw,ph:csz.ph,i:idx++,type});
        }
      });
      return {tpl,W,H,cells,type};
    }
    if(tpl==='prints'){
      const gap=Math.round(sh*.04),mar=Math.round(sh*.07),bw=W-2*mar,bh=H-2*mar; let best=null;
      for(const par of [3/2,1,4/5,2/3]){
        const pwU=par>=1?par:1,phU=par>=1?1:1/par,bU=.07*Math.min(pwU,phU),car=(pwU+2*bU)/(phU+2*bU);   // photo plus an even border of 7% of its short side
        for(let cols=1;cols<=n;cols++){
          const rows=Math.ceil(n/cols),cw=Math.min((bw-gap*(cols-1))/cols,(bh-gap*(rows-1))/rows*car),k=cw/(pwU+2*bU),area=k*pwU*k*phU;
          if(!best||area>best.area+1) best={area,par,cols,rows,cw,car,pwU,phU,bU};
        }
      }
      const rows=F.rowsOf(n,best.cols),nr=rows.length,cw=Math.round(best.cw),ch=Math.round(cw/best.car),cells=[]; let idx=0;
      const totH=nr*ch+(nr-1)*gap,y0=(H-totH)/2,k=cw/(best.pwU+2*best.bU),b=Math.round(best.bU*k);
      rows.forEach((cnt,r)=>{
        const totW=cnt*cw+(cnt-1)*gap,x0=(W-totW)/2;
        for(let j=0;j<cnt;j++){ const x=x0+j*(cw+gap),y=y0+r*(ch+gap),pw=cw-2*b,ph=ch-2*b; cells.push({x,y,w:cw,h:ch,cx:x+cw/2,cy:y+ch/2,rot:0,ar:pw/ph,pw,ph,b,i:idx++}); }
      });
      return {tpl,W,H,cells,gap};
    }
    // postcard: a paper card with one big print and two small ones, and a line of handwriting
    const cx0=W*.06,cy0=H*.045,cw=W*.88,chh=H*.91,pad=cw*.05,dateH=chh*.12,zx=cx0+pad,zy=cy0+pad,zw=cw-2*pad,zh=chh-2*pad-dateH,cells=[],b0=Math.min(W,H)*.012;
    const count=Math.min(3,n),vert=H>W*1.1,gap=pad*.8;
    const mk=(x,y,w,h,rot,i)=>{ const b=Math.max(4,Math.min(w,h)*.045); cells.push({x,y,w,h,cx:x+w/2,cy:y+h/2,rot,pw:w-2*b,ph:h-2*b,ar:(w-2*b)/(h-2*b),b,i}); };
    if(vert){
      const bigH=Math.min(zh*.62,zw/1.5),bigW=bigH*1.5,sm=Math.min((zw-gap)/2,zh-bigH-gap),smH=sm;
      mk(zx+(zw-bigW)/2,zy,bigW,bigH,-.012,0);
      if(count>=2){ const tw=count===2?sm:sm*2+gap,sx=zx+(zw-tw)/2,sy=zy+bigH+gap+(zh-bigH-gap-smH)/2; mk(sx,sy,sm,smH,.02,1); if(count>=3) mk(sx+sm+gap,sy,sm,smH,-.025,2); }
    }else{
      const bigW=Math.min(zw*.6,zh*1.2),bigH=Math.min(zh,bigW/1.2),smW=zw-bigW-gap,smH=Math.min((zh-gap)/2,smW);
      mk(zx,zy+(zh-bigH)/2,bigW,bigH,-.012,0);
      if(count>=2){ const sx=zx+bigW+gap+(smW-Math.min(smW,smH))/2,sw=Math.min(smW,smH),tot=count===2?sw:sw*2+gap,sy=zy+(zh-tot)/2; mk(sx,sy,sw,sw,.02,1); if(count>=3) mk(sx,sy+sw+gap,sw,sw,-.025,2); }
    }
    return {tpl,W,H,cells,card:{x:cx0,y:cy0,w:cw,h:chh,pad,dateH,b0}};
  },
  /* point (x,y) in canvas coords inside cell c (rotation-aware) */
  hitCell(c,x,y){
    if(!c.rot) return x>=c.x&&x<=c.x+c.w&&y>=c.y&&y<=c.y+c.h;
    const dx=x-c.cx,dy=y-c.cy,co=Math.cos(-c.rot),si=Math.sin(-c.rot),lx=dx*co-dy*si,ly=dx*si+dy*co; return Math.abs(lx)<=c.w/2&&Math.abs(ly)<=c.h/2;
  },
  hit(L,x,y){ for(let i=L.cells.length-1;i>=0;i--) if(FL.collage.hitCell(L.cells[i],x,y)) return i; return -1; },
  /* ---- drawing ---- */
  draw(c,W,H,tpl,L,o,photo){
    const F=FL.collage; c.setTransform(1,0,0,1,0,0); c.clearRect(0,0,W,H); F.bg(c,W,H,o.bg||'dark');
    ({contact:F._contact,polaroid:F._polaroid,prints:F._prints,postcard:F._postcard})[tpl].call(F,c,W,H,L,o,photo);
  },
  _text(c,txt,x,y,px,color,align,alpha){ c.save(); c.font='400 '+Math.round(px)+'px Cousine,"Courier New",monospace'; c.textAlign=align||'left'; c.textBaseline='middle'; c.fillStyle=color; c.globalAlpha=alpha==null?.85:alpha; try{ c.letterSpacing=(px*.14)+'px'; }catch(e){} c.fillText(txt,x,y); c.restore(); },
  _shadow(c,sh,k){ c.shadowColor='rgba(0,0,0,'+(.38*(k||1))+')'; c.shadowBlur=sh*.022; c.shadowOffsetX=sh*.006; c.shadowOffsetY=sh*.012; },
  /* grease pencil: a loose red ellipse around the cell, overshooting its own start, drawn twice */
  mark(c,cell,seed){
    const R=FL.mulberry(seed*7919+13),cx=cell.x+cell.w/2,cy=cell.y+cell.h/2,rx=cell.w*.58,ry=cell.h*.7,lw=Math.max(3,cell.h*.028),rot=(R()-.5)*.14;
    c.save(); c.translate(cx,cy); c.rotate(rot); c.lineCap='round'; c.lineJoin='round'; c.strokeStyle='#d8362b'; c.shadowColor='rgba(216,54,43,.35)'; c.shadowBlur=lw*.8;
    for(let pass=0;pass<2;pass++){
      const a0=R()*6.283,ph1=R()*6.283,ph2=R()*6.283,sx=1+(pass?.04:0),sy=1+(pass?.05:0);
      c.globalAlpha=pass?.55:.85; c.lineWidth=lw*(pass?.7:1); c.beginPath();
      const steps=64,sweep=6.283*1.1;
      for(let i=0;i<=steps;i++){
        const t=i/steps,a=a0+t*sweep,k=1+.035*Math.sin(3*a+ph1)+.025*Math.sin(5*a+ph2)+(t>.9?-.05*(t-.9)/.1:0);
        const px=Math.cos(a)*rx*sx*k,py=Math.sin(a)*ry*sy*k; if(i===0) c.moveTo(px,py); else c.lineTo(px,py);
      }
      c.stroke();
    }
    c.restore();
  },
  _contact(c,W,H,L,o,photo){
    const F=FL.collage,sh=Math.min(W,H),ink=F.INK[o.bg||'dark'],light=o.bg==='light'||o.bg==='paper';
    F._text(c,'DVLP · CONTACT SHEET',L.m,L.top*.46,sh*.017,ink,'left');
    F._text(c,(o.filmName||'').toUpperCase(),W-L.m,L.top*.46,sh*.017,ink,'right');
    F._text(c,o.roll?'FL-'+o.roll:'',L.m,H-L.bot*.5,sh*.014,ink,'left',.6);
    F._text(c,o.date||'',W-L.m,H-L.bot*.5,sh*.014,ink,'right',.6);
    for(const st of L.strips){
      const g=st.g,t=document.createElement('canvas'); t.width=g.W; t.height=g.H; const x=t.getContext('2d');
      const idx=Array.from({length:st.k},(_,j)=>st.first+j);
      const so={invert:false,nb:o.nb,nbs:idx.map(()=>o.nb),name:o.filmName,names:idx.map(()=>o.filmName),roll:o.roll,start:st.first+1,date:null};
      FL.stripBase(x,g,so);
      idx.forEach((pi,j)=>{ const cl=g.cells[j]; FL.stripPlace(x,g,j,photo(pi,cl.w,cl.h),so); });
      c.save(); F._shadow(c,sh,light?.7:1.4); c.drawImage(t,st.x,st.y); c.restore();
    }
    L.cells.forEach((cell,i)=>{ if(o.marks&&o.marks[i]) F.mark(c,cell,i+1); });
  },
  _card(c,cell,draw){ c.save(); c.translate(cell.cx,cell.cy); c.rotate(cell.rot||0); draw(c,-cell.w/2,-cell.h/2); c.restore(); },
  _polaroid(c,W,H,L,o,photo){
    const F=FL.collage,sh=Math.min(W,H);
    L.cells.forEach(cell=>{
      const cs=F.cardSize(L.type,cell.w),g=cs.g,t=document.createElement('canvas'); t.width=g.W; t.height=g.H; const x=t.getContext('2d');
      FL.drawFrame(x,L.type,g,{}); x.drawImage(photo(cell.i,g.w,g.h),g.x,g.y,g.w,g.h);
      F._card(c,cell,(cx,ox,oy)=>{ cx.save(); F._shadow(cx,sh); cx.drawImage(t,ox,oy,cell.w,cell.h); cx.restore(); });
    });
  },
  _bordered(c,W,H,L,o,photo,cell,sh){
    const F=FL.collage,t=document.createElement('canvas'); t.width=Math.round(cell.w); t.height=Math.round(cell.h); const x=t.getContext('2d'),b=Math.round(cell.b);
    const pw=t.width-2*b,ph=t.height-2*b;
    const gr=x.createLinearGradient(0,0,t.width,t.height); gr.addColorStop(0,'#f8f4ea'); gr.addColorStop(1,'#efe9da'); x.fillStyle=gr; x.fillRect(0,0,t.width,t.height);
    x.drawImage(photo(cell.i,pw,ph),b,b,pw,ph);
    x.strokeStyle='rgba(60,45,25,.25)'; x.lineWidth=Math.max(1,t.width/700); x.strokeRect(b-.5,b-.5,pw+1,ph+1);
    F._card(c,cell,(cx,ox,oy)=>{ cx.save(); F._shadow(cx,sh,.8); cx.drawImage(t,ox,oy,cell.w,cell.h); cx.restore(); });
  },
  _prints(c,W,H,L,o,photo){ const sh=Math.min(W,H); L.cells.forEach(cell=>FL.collage._bordered(c,W,H,L,o,photo,cell,sh)); },
  _postcard(c,W,H,L,o,photo){
    const F=FL.collage,sh=Math.min(W,H),cd=L.card;
    c.save(); c.translate(cd.x+cd.w/2,cd.y+cd.h/2); c.rotate(-.006); F._shadow(c,sh,1.3);
    const gr=c.createLinearGradient(-cd.w/2,-cd.h/2,cd.w/2,cd.h/2); gr.addColorStop(0,'#f6f1e4'); gr.addColorStop(1,'#ece5d3'); c.fillStyle=gr; c.fillRect(-cd.w/2,-cd.h/2,cd.w,cd.h); c.restore();
    c.save(); c.translate(cd.x+cd.w/2,cd.y+cd.h/2); c.rotate(-.006); c.strokeStyle='rgba(90,70,40,.18)'; c.lineWidth=Math.max(1,sh/900); c.strokeRect(-cd.w/2+cd.pad*.35,-cd.h/2+cd.pad*.35,cd.w-cd.pad*.7,cd.h-cd.pad*.7); c.restore();
    L.cells.forEach((cell,k)=>{
      F._bordered(c,W,H,L,o,photo,cell,sh);
      if(k===0){ F._tape(c,cell,-1); F._tape(c,cell,1); }
    });
    // the date line, in ink
    const dy=cd.y+cd.h-cd.pad-cd.dateH*.55,dx=cd.x+cd.pad*1.4;
    F.handwrite(c,o.date||'',dx,dy,cd.dateH*.48,'#2b3a67',17);
    F._text(c,'DVLP · '+(o.filmName||'').toUpperCase(),cd.x+cd.w-cd.pad*1.2,cd.y+cd.h-cd.pad-cd.dateH*.3,sh*.0125,'#7b6e5a','right',.8);
  },
  _tape(c,cell,side){
    const w=cell.w*.2,h=cell.h*.075,x=cell.cx+side*(cell.w/2-w*.1),y=cell.cy-cell.h/2+h*.1;
    c.save(); c.translate(x,y); c.rotate(side*.7+(cell.rot||0)); c.globalAlpha=.62; const g=c.createLinearGradient(0,-h/2,0,h/2); g.addColorStop(0,'#f1e5b2'); g.addColorStop(1,'#e4d79c'); c.fillStyle=g; c.fillRect(-w/2,-h/2,w,h);
    c.globalAlpha=.25; c.fillStyle='#fff'; c.fillRect(-w/2,-h/2,w,h*.2); c.restore();
  },
  /* ---- a hand: digits and separators written as pen strokes with a wobble and a lean, so a date line reads as handwriting ---- */
  GLYPHS:{
    '0':[[.5,0],[.18,.2],[.1,.55],[.3,.95],[.6,.95],[.88,.6],[.85,.25],[.55,0],[.35,.05]],
    '1':[[.25,.25],[.5,0],[.52,.5],[.5,1]],
    '2':[[.1,.22],[.3,.02],[.7,.02],[.85,.28],[.5,.62],[.1,1],[.92,1]],
    '3':[[.12,.1],[.55,0],[.82,.2],[.45,.48],[.82,.7],[.7,.95],[.35,1],[.08,.88]],
    '4':[[.7,1],[.68,0],[.08,.68],[.95,.66]],
    '5':[[.85,.02],[.22,.02],[.15,.45],[.55,.38],[.85,.62],[.75,.95],[.4,1],[.1,.88]],
    '6':[[.78,.05],[.32,.3],[.14,.7],[.4,1],[.8,.85],[.68,.52],[.25,.6]],
    '7':[[.08,.05],[.9,.02],[.58,.5],[.38,1]],
    '8':[[.5,.5],[.18,.28],[.5,0],[.82,.28],[.5,.5],[.12,.75],[.5,1],[.88,.75],[.5,.5]],
    '9':[[.8,.4],[.5,0],[.2,.28],[.5,.58],[.82,.38],[.78,.78],[.4,1]],
    '.':[[.45,.92],[.5,.98]], '/':[[.75,.05],[.25,.98]], '-':[[.1,.55],[.9,.5]], "'":[[.55,.0],[.4,.25]], ' ':null
  },
  handwrite(c,txt,x,y,size,color,seed){
    const R=FL.mulberry(seed||3),G=FL.collage.GLYPHS; let px=x; const w=size*.62,lean=.16;
    c.save(); c.lineCap='round'; c.lineJoin='round'; c.strokeStyle=color; c.globalAlpha=.9;
    for(const ch of String(txt)){
      const gl=G[ch]; if(gl===null||gl===undefined){ px+=w*.5; continue; }
      const jx=(R()-.5)*size*.05,jy=(R()-.5)*size*.07,rot=(R()-.5)*.12,sc=.92+R()*.16; c.lineWidth=Math.max(1.6,size*.075*(.9+R()*.3));
      c.save(); c.translate(px+jx,y+jy); c.rotate(rot); c.transform(1,0,-lean,1,0,0);
      c.beginPath(); const P=gl.map(p=>[p[0]*w*sc+(R()-.5)*size*.02,(p[1]-.5)*size*sc+(R()-.5)*size*.025]);
      c.moveTo(P[0][0],P[0][1]);
      for(let i=1;i<P.length-1;i++){ const mx=(P[i][0]+P[i+1][0])/2,my=(P[i][1]+P[i+1][1])/2; c.quadraticCurveTo(P[i][0],P[i][1],mx,my); }
      const last=P[P.length-1]; c.lineTo(last[0],last[1]); if(P.length===2) c.lineTo(last[0]+.01,last[1]); c.stroke(); c.restore();
      px+=(ch==='.'||ch==="'")?w*.5:w*(1.02+R()*.12);
    }
    c.restore();
  }
};
