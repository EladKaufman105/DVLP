/* DVLP - crop + straighten geometry (pure maths, no DOM). Non-destructive: the edit state holds the numbers, the GPU samples the source through one 2x2 matrix.
   State c = {a:'orig'|'1:1'|'4:5'|'3:4'|'9:16'|'16:9'|'3:2'|'65:24'|'2.39', sw:swap orientation, q:quarter turns clockwise (0-3), fl:mirror, ang:straighten in degrees (+ = clockwise),
              px,py:0..1 position of the window inside the room that is left (0.5 = centred), z:zoom >= 1, safe:show the 9:16 safe zone}.
   Order of operations: source -> mirror -> quarter turns -> straighten + window. The window is the largest rectangle of the chosen aspect that fits inside the rotated picture
   (no empty corners), divided by the zoom. Result: output size in source pixels and the matrix {m,c} so that   uv = M * (v - 0.5) + C   (v = output coords 0..1, y up, same as the shader). */
window.FL=window.FL||{};
FL.CROP_AR={'1:1':1,'4:5':4/5,'3:4':3/4,'9:16':9/16,'16:9':16/9,'3:2':3/2,'65:24':65/24,'2.39':2.39};   // 65:24 = the panoramic 35 mm negative (24 x 65 mm), 2.39 = cinema scope
FL.CROP_LIST=['orig','1:1','4:5','3:4','9:16','16:9','3:2','65:24','2.39'];   // new presets are appended: old codes keep their meaning
FL.CROP_ANG=15;
FL.cropDef=function(){ return {a:'orig',sw:false,q:0,fl:false,ang:0,px:.5,py:.5,z:1,safe:false}; };
FL.cropIsId=function(c){ return !c||(c.a==='orig'&&!c.ar&&!c.q&&!c.fl&&!c.ang&&(c.z||1)<=1.0001); };
FL.cropClean=function(o){   // anything -> a valid state (used by paste, backup and look codes)
  const d=FL.cropDef(); o=o||{};
  const n=(v,a,b,def)=>{ v=Number(v); return isFinite(v)?Math.max(a,Math.min(b,v)):def; };
  return {a:FL.CROP_LIST.includes(o.a)?o.a:'orig',sw:!!o.sw,q:((Math.round(n(o.q,-8,8,0))%4)+4)%4,fl:!!o.fl,ang:Math.round(n(o.ang,-FL.CROP_ANG,FL.CROP_ANG,0)*10)/10,
    px:n(o.px,0,1,.5),py:n(o.py,0,1,.5),z:n(o.z,1,5,1),safe:!!o.safe};
};
FL.cropRatio=function(c){   // output aspect (w/h) for a preset, or null for "original"
  if(!c||c.ar) return c&&c.ar||null;
  if(c.a==='orig'||!FL.CROP_AR[c.a]) return null;
  const r=FL.CROP_AR[c.a]; return c.sw?1/r:r;
};
const _mul=(a,b)=>[a[0]*b[0]+a[1]*b[2],a[0]*b[1]+a[1]*b[3],a[2]*b[0]+a[3]*b[2],a[2]*b[1]+a[3]*b[3]];
/* W,H = source size in pixels. Returns {w,h (output px, rounded), cw,ch (exact), m:[m00,m01,m10,m11], c:[cx,cy], dxm,dym (room to move, px), Wq,Hq, th (rad), d:[dx,dy], id} */
FL.cropGeom=function(W,H,c){
  c=c||FL.cropDef();
  const q=((c.q|0)%4+4)%4, Wq=q&1?H:W, Hq=q&1?W:H;
  const ar=FL.cropRatio(c)||Wq/Hq;
  const th=(c.ang||0)*Math.PI/180, co=Math.cos(th), si=Math.sin(th), ac=Math.abs(co), as=Math.abs(si);
  const z=Math.max(1,c.z||1);
  const k=Math.min(Wq/(ar*ac+as),Hq/(ar*as+ac))/z, cw=k*ar, ch=k;
  const ex=(cw*ac+ch*as)/2, ey=(cw*as+ch*ac)/2;
  const dxm=Math.max(0,Wq/2-ex), dym=Math.max(0,Hq/2-ey);
  const dx=((c.px==null?.5:c.px)-.5)*2*dxm, dy=((c.py==null?.5:c.py)-.5)*2*dym;
  // I-space (rotated picture, centred, y up) -> source space: q quarter turns counter-clockwise, then undo the mirror
  let Lm=[1,0,0,1];
  for(let i=0;i<q;i++) Lm=_mul([0,-1,1,0],Lm);
  if(c.fl) Lm=_mul([-1,0,0,1],Lm);
  const R=[co,-si,si,co];                                   // straighten: output -> I space (counter-clockwise by ang, so the picture turns clockwise)
  const A=_mul(Lm,_mul(R,[cw,0,0,ch]));
  const m=[A[0]/W,A[1]/W,A[2]/H,A[3]/H];
  const dd=[Lm[0]*dx+Lm[1]*dy,Lm[2]*dx+Lm[3]*dy], cc=[.5+dd[0]/W,.5+dd[1]/H];
  const id=FL.cropIsId(c);
  return {w:id?W:Math.max(2,Math.round(cw)),h:id?H:Math.max(2,Math.round(ch)),cw,ch,m,c:cc,dxm,dym,Wq,Hq,th,d:[dx,dy],ar,id};
};
/* the 4 corners of the output in source uv (y up): for tests and for drawing the safe-zone */
FL.cropCorners=function(g){ const o=[]; for(const [x,y] of [[0,0],[1,0],[1,1],[0,1]]){ const vx=x-.5,vy=y-.5; o.push([g.m[0]*vx+g.m[1]*vy+g.c[0],g.m[2]*vx+g.m[3]*vy+g.c[1]]); } return o; };
/* what the renderer needs: output size + the 6-number xf [m00,m01,m10,m11,cx,cy] (null = identity). ar2 = extra centred crop on top (Instax window) */
FL.cropXf=function(W,H,c,ar2){
  const g=FL.cropGeom(W,H,c); let m=g.m.slice(),w=g.w,h=g.h;
  if(ar2){
    const a=w/h; let sx=1,sy=1; if(a>=ar2) sx=ar2/a; else sy=a/ar2;
    m=[m[0]*sx,m[1]*sy,m[2]*sx,m[3]*sy]; w=Math.max(2,Math.round(w*sx)); h=Math.max(2,Math.round(h*sy));
    return {w,h,xf:[m[0],m[1],m[2],m[3],g.c[0],g.c[1]],g};
  }
  return {w,h,xf:g.id?null:[m[0],m[1],m[2],m[3],g.c[0],g.c[1]],g};
};
/* the picture was dragged by (dx,dy) output pixels (y up, the content moved that way): new px,py from the state at the start of the drag */
FL.cropPan=function(W,H,c,dx,dy){
  const g=FL.cropGeom(W,H,c), co=Math.cos(g.th), si=Math.sin(g.th);
  const ox=-dx, oy=-dy, ix=co*ox-si*oy, iy=si*ox+co*oy;      // window moves against the content, in I space
  const nx=g.d[0]+ix, ny=g.d[1]+iy;
  return {px:g.dxm>0?Math.max(0,Math.min(1,nx/(2*g.dxm)+.5)):.5,py:g.dym>0?Math.max(0,Math.min(1,ny/(2*g.dym)+.5)):.5};
};
