/* DVLP - minimal EXIF writer: canvas JPEGs carry no EXIF, so the gallery would sort the print as "today".
   Splices one APP1 segment right after SOI: DateTime, DateTimeOriginal, DateTimeDigitized and Software. No GPS, no serials. */
window.FL=window.FL||{};
FL.dtString=function(d){const p=n=>(n<10?'0':'')+n;return d.getFullYear()+':'+p(d.getMonth()+1)+':'+p(d.getDate())+' '+p(d.getHours())+':'+p(d.getMinutes())+':'+p(d.getSeconds());};
/* 'YYYY-MM-DD' + 'HH:MM:SS' -> 'YYYY:MM:DD HH:MM:SS'; a Date or nothing -> now */
FL.dtFrom=function(x){
  if(x&&x.d&&/^\d{4}-\d\d-\d\d$/.test(x.d)) return x.d.replace(/-/g,':')+' '+(x.t||'12:00:00');
  return FL.dtString(x instanceof Date?x:new Date());
};
FL.buildExif=function(dt,software){
  const lat=t=>Uint8Array.from(t,c=>c.charCodeAt(0)<256?c.charCodeAt(0):63);   // EXIF ASCII is read as Latin-1 by most tools: keep the middle dot readable
  const sw=lat(software+'\0'), ds=lat(dt+'\0');   // dt is exactly 19 chars + NUL = 20
  const ifd0=8, n0=3, exifIfd=ifd0+2+n0*12+4, n1=3, dataAt=exifIfd+2+n1*12+4;
  const dtOff=dataAt, swOff=dataAt+20, len=swOff+sw.length+(sw.length&1);
  const b=new Uint8Array(len), v=new DataView(b.buffer);
  b[0]=0x4D;b[1]=0x4D;v.setUint16(2,42);v.setUint32(4,8);
  const ent=(o,tag,type,cnt,val)=>{v.setUint16(o,tag);v.setUint16(o+2,type);v.setUint32(o+4,cnt);if(type===3)v.setUint16(o+8,val);else v.setUint32(o+8,val);};
  v.setUint16(ifd0,n0);
  ent(ifd0+2,0x0131,2,sw.length,swOff);        // Software
  ent(ifd0+14,0x0132,2,20,dtOff);              // DateTime
  ent(ifd0+26,0x8769,4,1,exifIfd);             // Exif IFD pointer
  v.setUint32(ifd0+2+n0*12,0);
  v.setUint16(exifIfd,n1);
  ent(exifIfd+2,0x9000,7,4,0x30323330);        // ExifVersion "0230"
  ent(exifIfd+14,0x9003,2,20,dtOff);           // DateTimeOriginal
  ent(exifIfd+26,0x9004,2,20,dtOff);           // DateTimeDigitized
  v.setUint32(exifIfd+2+n1*12,0);
  b.set(ds,dtOff); b.set(sw,swOff);
  const seg=new Uint8Array(4+6+len), sv=new DataView(seg.buffer);
  seg[0]=0xFF;seg[1]=0xE1;sv.setUint16(2,2+6+len);seg.set([0x45,0x78,0x69,0x66,0,0],4);seg.set(b,10);
  return seg;
};
/* blob = JPEG; returns a new JPEG blob with EXIF, or the original on any problem */
FL.addExif=async function(blob,dt,software){
  try{
    const buf=new Uint8Array(await blob.arrayBuffer());
    if(buf[0]!==0xFF||buf[1]!==0xD8) return blob;
    return new Blob([buf.subarray(0,2),FL.buildExif(dt,software),buf.subarray(2)],{type:'image/jpeg'});
  }catch(e){ return blob; }
};
