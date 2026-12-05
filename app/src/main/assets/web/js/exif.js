/* DVLP - minimal EXIF reader/writer. Canvas JPEGs carry no EXIF, so the gallery would sort the print as "today" and lose the camera.
   Writes one APP1 segment (after the JFIF APP0 when there is one): Software, DateTime(+Original/Digitized), Orientation = 1 (the pixels are already
   rotated) and, when the source had them, Make, Model, LensModel, ISO, ExposureTime, FNumber, FocalLength. No GPS, no serial numbers. */
window.FL=window.FL||{};
FL.dtString=function(d){const p=n=>(n<10?'0':'')+n;return d.getFullYear()+':'+p(d.getMonth()+1)+':'+p(d.getDate())+' '+p(d.getHours())+':'+p(d.getMinutes())+':'+p(d.getSeconds());};
/* 'YYYY-MM-DD' + 'HH:MM:SS' -> 'YYYY:MM:DD HH:MM:SS'; a Date or nothing -> now */
FL.dtFrom=function(x){
  if(x&&x.d&&/^\d{4}-\d\d-\d\d$/.test(x.d)) return x.d.replace(/-/g,':')+' '+(x.t||'12:00:00');
  return FL.dtString(x instanceof Date?x:new Date());
};

/* camera fields of a JPEG / TIFF-based RAW (buf = first few MB) -> {make,model,lens,iso,exp:[n,d],fnum:[n,d],focal:[n,d]} or null */
FL.exifFields=function(buf){
  try{
    const T=FL.exifTiff(buf); if(!T) return null;
    const {tiff,u16,u32,find,str,rat,ifd0}=T, f={};
    const clean=(s,n)=>{ s=(s||'').replace(/[^\x20-\x7e]/g,'').trim().slice(0,n||64); return s||null; };
    let e=find(ifd0,0x010F); if(e>=0) f.make=clean(str(e,64));
    e=find(ifd0,0x0110); if(e>=0) f.model=clean(str(e,64));
    const ex=find(ifd0,0x8769);
    if(ex>=0){
      const x=tiff+u32(ex+8);
      e=find(x,0x829A); if(e>=0) f.exp=rat(e);
      e=find(x,0x829D); if(e>=0) f.fnum=rat(e);
      e=find(x,0x8827); if(e>=0&&u16(e+2)===3&&u32(e+4)>=1) f.iso=u16(e+8);
      if(!f.iso){ e=find(x,0x8833); if(e>=0&&u16(e+2)===4) f.iso=u32(e+8); }
      e=find(x,0x920A); if(e>=0) f.focal=rat(e);
      e=find(x,0xA434); if(e>=0) f.lens=clean(str(e,64));
    }
    for(const k of Object.keys(f)) if(f[k]==null) delete f[k];
    if(f.iso&&(f.iso<1||f.iso>10000000)) delete f.iso;
    return Object.keys(f).length?f:null;
  }catch(e){ return null; }
};

FL.buildExif=function(dt,software,f){
  f=f||{};
  const lat=t=>Uint8Array.from(t,c=>c.charCodeAt(0)<256?c.charCodeAt(0):63);   // EXIF ASCII is read as Latin-1 by most tools: keep the middle dot readable
  const asc=s=>lat(s+'\0');
  const sh=n=>Uint8Array.of(n>>8&255,n&255);
  const rt=r=>{ const b=new Uint8Array(8),v=new DataView(b.buffer); v.setUint32(0,Math.max(0,Math.round(r[0]))>>>0); v.setUint32(4,Math.max(1,Math.round(r[1]))>>>0); return b; };
  const A=[],B=[];   // IFD0, Exif IFD: {tag,type,cnt,val}
  const add=(L,tag,type,cnt,val)=>L.push({tag,type,cnt,val});
  if(f.make) add(A,0x010F,2,f.make.length+1,asc(f.make));
  if(f.model) add(A,0x0110,2,f.model.length+1,asc(f.model));
  add(A,0x0112,3,1,sh(1));                                  // Orientation: top-left (already applied to the pixels)
  add(A,0x0131,2,software.length+1,asc(software));          // Software
  add(A,0x0132,2,20,asc(dt));                               // DateTime
  if(f.exp&&f.exp[1]) add(B,0x829A,5,1,rt(f.exp));
  if(f.fnum&&f.fnum[1]) add(B,0x829D,5,1,rt(f.fnum));
  if(f.iso) add(B,0x8827,3,1,sh(Math.min(65535,f.iso)));
  add(B,0x9000,7,4,Uint8Array.of(0x30,0x32,0x33,0x30));     // ExifVersion "0230"
  add(B,0x9003,2,20,asc(dt)); add(B,0x9004,2,20,asc(dt));   // DateTimeOriginal, DateTimeDigitized
  if(f.focal&&f.focal[1]) add(B,0x920A,5,1,rt(f.focal));
  if(f.lens) add(B,0xA434,2,f.lens.length+1,asc(f.lens));
  const ifd0=8, n0=A.length+1, exifIfd=ifd0+2+n0*12+4, n1=B.length, dataAt=exifIfd+2+n1*12+4;
  add(A,0x8769,4,1,new Uint8Array(4));                      // Exif IFD pointer (filled below)
  let pos=dataAt;
  for(const L of [A,B]) for(const e of L) if(e.val.length>4){ e.off=pos; pos+=e.val.length+(e.val.length&1); }
  const len=pos, b=new Uint8Array(len), v=new DataView(b.buffer);
  b[0]=0x4D;b[1]=0x4D;v.setUint16(2,42);v.setUint32(4,8);
  const put=(o,L,next)=>{
    v.setUint16(o,L.length);
    L.forEach((e,i)=>{
      const q=o+2+i*12; v.setUint16(q,e.tag); v.setUint16(q+2,e.type); v.setUint32(q+4,e.cnt);
      if(e.tag===0x8769) v.setUint32(q+8,exifIfd);
      else if(e.val.length<=4) b.set(e.val,q+8);
      else{ v.setUint32(q+8,e.off); b.set(e.val,e.off); }
    });
    v.setUint32(o+2+L.length*12,next||0);
  };
  A.sort((x,y)=>x.tag-y.tag);
  put(ifd0,A,0); put(exifIfd,B,0);
  const seg=new Uint8Array(4+6+len), sv=new DataView(seg.buffer);
  seg[0]=0xFF;seg[1]=0xE1;sv.setUint16(2,2+6+len);seg.set([0x45,0x78,0x69,0x66,0,0],4);seg.set(b,10);
  return seg;
};
/* blob = JPEG; returns a new JPEG blob with EXIF (and `extra`, e.g. the XMP segment from FL.xmp.segment, right after it), or the original on any problem. The APP1 goes right after the JFIF APP0 (if any). */
FL.addExif=async function(blob,dt,software,fields,extra){
  try{
    const buf=new Uint8Array(await blob.arrayBuffer());
    if(buf[0]!==0xFF||buf[1]!==0xD8) return blob;
    let at=2;
    if(buf[2]===0xFF&&buf[3]===0xE0&&buf[6]===0x4A&&buf[7]===0x46&&buf[8]===0x49&&buf[9]===0x46) at=4+((buf[4]<<8)|buf[5]);   // JFIF
    const parts=[buf.subarray(0,at),FL.buildExif(dt,software,fields)]; if(extra) parts.push(extra);   // extra = more APP1 segments (the XMP recipe)
    parts.push(buf.subarray(at));
    return new Blob(parts,{type:'image/jpeg'});
  }catch(e){ return blob; }
};
