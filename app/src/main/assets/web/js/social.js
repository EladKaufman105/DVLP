/* DVLP - strips for social: carousel split (one wide 35 mm strip cut into slides that tile seamlessly when swiped) and the vertical story strip (9:16).
   Pure geometry + compositing; the page renders the strip itself (FL.stripGeom / FL.stripBase / FL.stripPlace) and hands the canvas in. */
window.FL=window.FL||{};
FL.social={
  SLIDE:{'45':[1080,1350],'11':[1080,1080]},
  STORY:[1080,1920],
  stripLen(n){ return 22+38*n; },                                  // mm, same as FL.stripGeom('neg')
  /* carousel plan: N slides so that the strip is about 58% of a slide tall and runs edge to edge across all slides */
  carouselPlan(n,kind,scale){
    const k=scale||1,sd=FL.social.SLIDE[kind]||FL.social.SLIDE['45'],sw=Math.round(sd[0]*k),sh=Math.round(sd[1]*k),L=FL.social.stripLen(n);
    const s0=.58*sh/35,N=Math.max(2,Math.min(10,Math.round(L*s0/sw)));
    return {N,sw,sh,W:N*sw,H:sh,L,long:N*sw,kind};
  },
  /* one wide PHOTO (already with its frame) cut into 4:5 slides: N = round(aspect / 0.8) clamped to 2..10, one canvas N slides wide; ok = wide enough (aspect >= 1.5).
     fit = where the picture lands on that canvas (contain, centred); scale 1 = 1080 x 1350 per slide */
  WIDE_MIN:1.5,
  widePlan(ar,scale){
    const k=scale||1,sd=FL.social.SLIDE['45'],sw=Math.round(sd[0]*k),sh=Math.round(sd[1]*k);
    ar=Number(ar)||0;
    const N=Math.max(2,Math.min(10,Math.round(ar/(sd[0]/sd[1])))),W=N*sw,H=sh,s=Math.min(W/Math.max(ar,1e-6),H),pw=Math.round(Math.min(W,s*ar)),ph=Math.round(Math.min(H,s));
    return {ok:ar>=FL.social.WIDE_MIN,N,sw,sh,W,H,ar,fit:{x:Math.round((W-pw)/2),y:Math.round((H-ph)/2),w:pw,h:ph}};
  },
  /* the wide canvas: dark background + the picture contained and centred */
  wideCompose(img,plan){
    const cv=document.createElement('canvas'); cv.width=plan.W; cv.height=plan.H; const c=cv.getContext('2d'),f=plan.fit;
    FL.social.bg(c,plan.W,plan.H,f.h); c.imageSmoothingQuality='high'; c.drawImage(img,f.x,f.y,f.w,f.h);
    return cv;
  },
  /* one wide canvas: lightbox-ish dark background (depends on y only, so it is seamless) + the strip across the full width, vertically centred */
  carouselCompose(strip,plan){
    const cv=document.createElement('canvas'); cv.width=plan.W; cv.height=plan.H; const c=cv.getContext('2d');
    FL.social.bg(c,plan.W,plan.H,strip.height);
    c.drawImage(strip,0,Math.round((plan.H-strip.height)/2));
    return cv;
  },
  bg(c,W,H,stripH){
    const g=c.createLinearGradient(0,0,0,H); g.addColorStop(0,'#0b0908'); g.addColorStop(.5,'#1f1813'); g.addColorStop(1,'#0b0908');
    c.fillStyle=g; c.fillRect(0,0,W,H);
    // a faint warm backlight band behind the strip
    const cy=H/2,r=Math.max(stripH||0,H*.3);
    const g2=c.createLinearGradient(0,cy-r,0,cy+r); g2.addColorStop(0,'rgba(255,120,60,0)'); g2.addColorStop(.5,'rgba(255,120,60,.10)'); g2.addColorStop(1,'rgba(255,120,60,0)');
    c.fillStyle=g2; c.fillRect(0,cy-r,W,2*r);
  },
  /* cut the wide canvas into plan.N canvases of plan.sw x plan.sh */
  slices(cv,plan){
    const out=[];
    for(let i=0;i<plan.N;i++){ const s=document.createElement('canvas'); s.width=plan.sw; s.height=plan.sh; s.getContext('2d').drawImage(cv,i*plan.sw,0,plan.sw,plan.sh,0,0,plan.sw,plan.sh); out.push(s); }
    return out;
  },
  /* story: the strip runs top to bottom; geometry of the (horizontal) strip drawn at scale s and where it lands on a W x H canvas */
  storyScale(n,W,H){ return Math.min(H*.95/FL.social.stripLen(n),W*.62/35); },
  /* cell rects of the rotated strip in canvas coords: horizontal cell (x,y,w,h) -> portrait rect; the strip turns 90 degrees clockwise (first frame on top) */
  storyCells(g,W,H){
    const sw=g.H,len=g.W,x0=Math.round((W-sw)/2),y0=Math.round((H-len)/2),tx=x0+sw;
    return {x0,y0,tx,cells:g.cells.map(cl=>({x:tx-cl.y-cl.h,y:y0+cl.x,w:cl.h,h:cl.w,ar:cl.h/cl.w}))};
  },
  storyCompose(strip,g,W,H){
    const cv=document.createElement('canvas'); cv.width=W; cv.height=H; const c=cv.getContext('2d');
    FL.social.bg(c,W,H,strip.height);
    const m=FL.social.storyCells(g,W,H);
    c.save(); c.translate(m.tx,m.y0); c.rotate(Math.PI/2); c.drawImage(strip,0,0); c.restore();
    return {cv,cells:m.cells};
  },
  /* a portrait canvas (frame content) turned 90 degrees counter-clockwise into a landscape one: it goes into the horizontal strip, which is then turned clockwise */
  turnCCW(src,dst){
    dst.width=src.height; dst.height=src.width; const x=dst.getContext('2d'); x.setTransform(1,0,0,1,0,0); x.clearRect(0,0,dst.width,dst.height);
    x.translate(0,dst.height); x.rotate(-Math.PI/2); x.drawImage(src,0,0); x.setTransform(1,0,0,1,0,0);
    return dst;
  }
};
