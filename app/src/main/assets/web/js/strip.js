/* DVLP - strip maker renderer: a 35 mm film strip (positive or orange-mask negative) or a photobooth strip.
   Layout is in millimetres (35 mm) or 1200-unit paper space (booth); `s` scales it to pixels. The controller renders each frame (GL) at geom.cells[i] size. */
window.FL=window.FL||{};
FL.STRIP_MAX={neg:6,booth:4,story:6,collage:9};
FL.stripGeom=function(style,n,o){
  o=o||{};
  if(style==='booth'){
    const k=o.s||(o.w||1200)/1200,fw=1080,fh=810,gap=40,top=60,bot=180;
    const H=top+n*fh+(n-1)*gap+bot;
    return {style,s:k,W:Math.round(1200*k),H:Math.round(H*k),ar:fw/fh,cells:Array.from({length:n},(_,i)=>({x:Math.round(60*k),y:Math.round((top+i*(fh+gap))*k),w:Math.round(fw*k),h:Math.round(fh*k)}))};
  }
  const lead=13,tail=11,pitch=38,L=lead+n*pitch-2+tail,s=o.s||(o.long||4000)/L;
  return {style,s,L,W:Math.round(L*s),H:Math.round(35*s),ar:1.5,cells:Array.from({length:n},(_,i)=>({x:Math.round((lead+i*pitch)*s),y:Math.round(5.5*s),w:Math.round(36*s),h:Math.round(24*s)}))};
};

FL.stripBase=function(c,g,o){
  const s=g.s;
  c.setTransform(1,0,0,1,0,0);
  if(g.style==='booth'){
    const gr=c.createLinearGradient(0,0,g.W,0); gr.addColorStop(0,'#f1ece0'); gr.addColorStop(.5,'#f6f2e8'); gr.addColorStop(1,'#efe9dc');
    c.fillStyle=gr; c.fillRect(0,0,g.W,g.H);
    return;
  }
  const neg=!!o.invert,grey=neg&&o.nb==='neutral';   // B&W negatives have a clear (grey) base, colour negatives the orange mask
  const gr=c.createLinearGradient(0,0,0,g.H);
  if(grey){ gr.addColorStop(0,'#74787a'); gr.addColorStop(.5,'#84888a'); gr.addColorStop(1,'#6f7375'); }
  else if(neg){ gr.addColorStop(0,'#b25a20'); gr.addColorStop(.5,'#c46c2a'); gr.addColorStop(1,'#a9531b'); }
  else { gr.addColorStop(0,'#150f0b'); gr.addColorStop(.5,'#1d1510'); gr.addColorStop(1,'#120c09'); }
  c.fillStyle=gr; c.fillRect(0,0,g.W,g.H);
  // sprocket holes (backlit: pale) and edge print (orange on colour film; neutral when the film is B&W / has no orange base)
  const warm=o.nb==null||o.nb==='orange';
  FL.drawSprockets(c,g.W,g.H,s,{hole:grey?'#ecefef':neg?'#f1d9b4':warm?'#d9d1c1':'#d4d4d0',off:2*s});
  const col=grey?'#f3f4f4':neg?'#ffd9a0':warm?'#f08a30':'#d6d6d2',px=1.5*s,top=4.45*s,bot=g.H-4.45*s;
  g.cells.forEach((cl,i)=>{
    const n=(o.start||12)+i;
    FL.edgeText(c,'▸ '+n,cl.x+.9*s,top,px,col,'left',true);
    const cn=(o.names&&o.names[i]?o.names[i]:(o.name||'')).toUpperCase();
    FL.edgeText(c,cn,cl.x+cl.w/2,top,px,col,'center',true);
    if(o.roll) FL.edgeText(c,'FL-'+o.roll,cl.x+cl.w-.9*s,top,px,col,'right',true);
    FL.edgeText(c,n+'A',cl.x+.9*s,bot,px,col,'left',true);
    FL.edgeText(c,'▸ '+n+'A',cl.x+cl.w-.9*s,bot,px,col,'right',true);
  });
};

/* places a rendered frame (canvas already at cell size) into cell i */
FL.stripPlace=function(c,g,i,fr,o){
  const cl=g.cells[i],s=g.s;
  c.save();
  const r=g.style==='booth'?6*s:.7*s;
  c.beginPath(); c.roundRect?c.roundRect(cl.x,cl.y,cl.w,cl.h,r):c.rect(cl.x,cl.y,cl.w,cl.h); c.clip();
  if(g.style==='neg'&&o.invert){
    // orange-mask negative: invert, tint through the mask, lift the shadows like the unexposed base
    const t=o.tmp||(o.tmp=document.createElement('canvas')); t.width=cl.w; t.height=cl.h;
    const x=t.getContext('2d'); x.globalCompositeOperation='source-over'; x.drawImage(fr,0,0,cl.w,cl.h);
    x.globalCompositeOperation='difference'; x.fillStyle='#fff'; x.fillRect(0,0,cl.w,cl.h);
    const grey=o.nbs&&o.nbs[i]==='neutral';
    x.globalCompositeOperation='multiply'; x.fillStyle=grey?'#f4f4f4':'#ffa866'; x.fillRect(0,0,cl.w,cl.h);
    x.globalCompositeOperation='lighter'; x.fillStyle=grey?'#1d1f20':'#4a1f06'; x.fillRect(0,0,cl.w,cl.h);
    x.globalCompositeOperation='source-over';
    c.drawImage(t,cl.x,cl.y);
  } else c.drawImage(fr,cl.x,cl.y,cl.w,cl.h);
  if(o.date&&o.dateLate&&g.style==='neg') FL.drawDate(c,cl,o.date,o.dfmt);   // negative view: the stamp stays on top; otherwise it is drawn into the frame before grain
  c.restore();
  c.save(); c.strokeStyle=g.style==='booth'?'rgba(0,0,0,.28)':'rgba(0,0,0,.45)'; c.lineWidth=Math.max(1,s*(g.style==='booth'?1.5:.12));
  c.beginPath(); c.roundRect?c.roundRect(cl.x-.5,cl.y-.5,cl.w+1,cl.h+1,r):c.rect(cl.x-.5,cl.y-.5,cl.w+1,cl.h+1); c.stroke(); c.restore();
};

FL.stripFinish=function(c,g,o){
  if(g.style!=='booth') return;
  const s=g.s,last=g.cells[g.cells.length-1],cy=last.y+last.h,mid=g.W/2;
  const fam='"Cousine","Courier New",monospace';
  c.save(); c.textAlign='center'; c.textBaseline='middle'; c.fillStyle='#3b342d';
  if(o.date){
    const t=FL.dateText(o.date,o.dfmt)||'';
    c.font='700 '+Math.round(54*s)+'px '+fam; c.globalAlpha=.88; c.fillText(t,mid,cy+(g.H-cy)*.4);
  }
  c.font='400 '+Math.round(25*s)+'px '+fam; c.globalAlpha=.5; c.fillText('DVLP · '+(o.name||'').toUpperCase(),mid,cy+(g.H-cy)*(o.date?.76:.5));
  c.restore();
};
