/* DVLP - the recipe inside the file. One XMP APP1 packet (namespace https://eladkaufman105.github.io/DVLP/ns/1.0/) next to the EXIF APP1:
     dvlp:version  the app version that made the print
     dvlp:recipe   the compact look code (+ "~" + crop) - see FL.rcode in roll.js
     dvlp:src      a content hash of the original file (only to find the original again in the roll on the same device)
   No GPS, no device id. read() finds the packet in the first part of any JPEG. */
window.FL=window.FL||{};
FL.xmp={
  NS:'https://eladkaufman105.github.io/DVLP/ns/1.0/',
  HDR:'http://ns.adobe.com/xap/1.0/\0',
  esc:s=>String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;'),
  /* p = {version, recipe, src?} -> the XML packet text */
  packet(p){
    const X=FL.xmp, a=(k,v)=>v?' dvlp:'+k+'="'+X.esc(v)+'"':'';
    return '<?xpacket begin="﻿" id="W5M0MpCehiHzreSzNTczkc9d"?>\n<x:xmpmeta xmlns:x="adobe:ns:meta/"><rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">'
      +'<rdf:Description rdf:about="" xmlns:dvlp="'+X.NS+'"'+a('version',p.version)+a('recipe',p.recipe)+a('src',p.src)+'/></rdf:RDF></x:xmpmeta>\n<?xpacket end="w"?>';
  },
  /* the APP1 segment (FFE1 + length + header + packet), or null if it would not fit */
  segment(p){
    const X=FL.xmp, h=new TextEncoder().encode(X.HDR), b=new TextEncoder().encode(X.packet(p)), len=2+h.length+b.length;
    if(len>65533) return null;
    const s=new Uint8Array(2+len); s[0]=0xFF; s[1]=0xE1; s[2]=len>>8; s[3]=len&255; s.set(h,4); s.set(b,4+h.length); return s;
  },
  /* buf = the first bytes of a JPEG (Uint8Array / ArrayBuffer) -> {version, recipe, src} or null */
  read(buf){
    try{
      const u=buf instanceof Uint8Array?buf:new Uint8Array(buf), X=FL.xmp, hl=X.HDR.length;
      if(u[0]!==0xFF||u[1]!==0xD8) return null;
      let o=2;
      while(o+4<u.length){
        if(u[o]!==0xFF){ o++; continue; }
        const mk=u[o+1]; if(mk===0xFF){ o++; continue; }
        if(mk===0xDA||mk===0xD9) break;
        if(mk>=0xD0&&mk<=0xD8||mk===0x01){ o+=2; continue; }
        const len=(u[o+2]<<8)|u[o+3]; if(len<2) break;
        if(mk===0xE1&&o+4+hl<=u.length){
          let m=true; for(let i=0;i<hl;i++) if(u[o+4+i]!==X.HDR.charCodeAt(i)){ m=false; break; }
          if(m){
            const end=Math.min(u.length,o+2+len), t=new TextDecoder().decode(u.subarray(o+4+hl,end));
            if(t.indexOf(X.NS)<0) return null;
            const g=k=>{ const r=new RegExp('dvlp:'+k+'="([^"]*)"').exec(t); return r?r[1]:null; };
            const recipe=g('recipe'); if(!recipe) return null;
            return {version:g('version')||'',recipe,src:g('src')||''};
          }
        }
        o+=2+len;
      }
      return null;
    }catch(e){ return null; }
  },
  /* content hash of a file/blob: SHA-256 (first 16 hex) where crypto.subtle exists, else a 53-bit string hash. Prefixed so the two never compare equal by accident. */
  async hash(blob){
    try{
      const ab=await blob.arrayBuffer();
      try{
        if(window.crypto&&crypto.subtle){
          const d=new Uint8Array(await crypto.subtle.digest('SHA-256',ab)); let s='s'; for(let i=0;i<8;i++) s+=(d[i]<16?'0':'')+d[i].toString(16); return s;
        }
      }catch(e){}
      const u=new Uint8Array(ab); let h1=0xdeadbeef,h2=0x41c6ce57;
      for(let i=0;i<u.length;i++){ h1=Math.imul(h1^u[i],2654435761); h2=Math.imul(h2^u[i],1597334677); }
      h1=Math.imul(h1^(h1>>>16),2246822507)^Math.imul(h2^(h2>>>13),3266489909); h2=Math.imul(h2^(h2>>>16),2246822507)^Math.imul(h1^(h1>>>13),3266489909);
      return 'c'+((h2>>>0).toString(16).padStart(8,'0')+(h1>>>0).toString(16).padStart(8,'0'));
    }catch(e){ return ''; }
  }
};
