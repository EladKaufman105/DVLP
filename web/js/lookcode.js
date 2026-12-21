/* DVLP - share a look: film + every setting as a short, versioned text code (base64url) that people copy and paste, and a QR code of the same text drawn locally (js/qrcode.js). Old links (…/DVLP/#look=<code>) still import, but the app no longer makes links.
   Layout (bytes): 0 version | 1-2 film hash | 3 strength | 4 grain | 5 flags | 6 scan/push/frame | 7 leak | 8 dust | 9-11 seed | [hal] | [7 x int8 light] | [2 x sharp, denoise] | [name len + utf8] | last: checksum.
   flags: 1 hal, 2 date, 4 light, 8 details, 16 name, 32+64 date format, 128 Deep process (spectral film strip). A clear bit means OFF: codes made before it existed, and codes made with the switch off, were rendered without it and keep doing so, even though Deep process is now ON by default for a person's own edits (0.1.12).   The film is a 16-bit hash of its slug, so the order of the film list can change without breaking old codes. */
window.FL=window.FL||{};
FL.look={
  VER:1,
  BASE:'https://eladkaufman105.github.io/DVLP/',
  SCANS:['none','frontier','noritsu'], PUSHES:[-1,0,1,2], FRAMES:['none','neg35','polaroid','instax','print','pan'],
  hash16(s){ let h=0x811c9dc5; for(let i=0;i<s.length;i++){ h^=s.charCodeAt(i); h=Math.imul(h,16777619)>>>0; } return (h^(h>>>16))&0xffff; },
  b64(u8){ let s=''; for(let i=0;i<u8.length;i++) s+=String.fromCharCode(u8[i]); return btoa(s).replace(/\+/g,'-').replace(/\//g,'_').replace(/=+$/,''); },
  unb64(t){ t=t.replace(/-/g,'+').replace(/_/g,'/'); while(t.length%4) t+='='; const s=atob(t),u=new Uint8Array(s.length); for(let i=0;i<s.length;i++) u[i]=s.charCodeAt(i); return u; },
  sum(u8,n){ let a=0x5a; for(let i=0;i<n;i++) a=((a<<1)|(a>>7))&255^u8[i]; return a&255; },
  /* a name for a look: no control / direction / zero-width characters, single spaces, at most 24 characters (by code point, never half an emoji); maxBytes also caps its utf8 size (the code stores at most 48 bytes) */
  cleanName(s,maxBytes){
    s=String(s==null?'':s).replace(/[\u0000-\u001f\u007f-\u009f\u00ad\u200b-\u200f\u2028-\u202e\u2060-\u2064\ufeff]/g,' ').replace(/\s+/g,' ').trim();
    let out='',n=0,b=0;
    for(const ch of s){ const cb=new TextEncoder().encode(ch).length; if(n>=24||(maxBytes&&b+cb>maxBytes)) break; out+=ch; n++; b+=cb; }
    return out.trim();
  },
  /* L = a look {he, film (slug), strength, grain, hal?, leak, dust, seed, frame, date, dfmt?, scan?, push?, lt?, det?} */
  encode(L){
    const F=FL.look, c=(v,a,b)=>{ v=Math.round(Number(v)); return isFinite(v)?Math.max(a,Math.min(b,v)):0; };
    const out=[F.VER], h=F.hash16(L.film||''); out.push(h>>8,h&255);
    out.push(c(L.strength==null?100:L.strength,0,100),c(L.grain,0,100));
    const hasHal=L.hal!=null, lt=L.lt&&Object.keys(FL.LT_DEF).some(k=>L.lt[k]), det=L.det&&(L.det.sharp||L.det.dn);
    const name=F.cleanName(L.he,48), nb=name?Array.from(new TextEncoder().encode(name)):[];
    const df=Math.max(0,FL.DATE_FMTS.indexOf(L.dfmt));
    out.push((hasHal?1:0)|(L.date?2:0)|(lt?4:0)|(det?8:0)|(nb.length?16:0)|(df<<5)|(L.deep?128:0));
    const sc=Math.max(0,F.SCANS.indexOf(L.scan)), pu=Math.max(0,F.PUSHES.indexOf(L.push==null?0:L.push)), fr=Math.max(0,F.FRAMES.indexOf(L.frame));
    out.push(sc|(pu<<2)|(fr<<4));
    out.push(c(L.leak,0,100),c(L.dust,0,100));
    const sd=Math.max(0,Math.min(0xffffff,Math.round(Number(L.seed)||1))); out.push(sd>>16&255,sd>>8&255,sd&255);
    if(hasHal) out.push(c(L.hal,0,100));
    if(lt){ const o=L.lt; out.push(...[c(o.ev/5,-40,40),c(o.ct,-100,100),c(o.hi,-100,100),c(o.sh,-100,100),c(o.temp,-100,100),c(o.tint,-100,100),c(o.sat,-100,100)].map(v=>v&255)); }
    if(det) out.push(c(L.det.sharp,0,100),c(L.det.dn,0,100));
    if(nb.length) out.push(nb.length,...nb);
    const u=Uint8Array.from(out); const full=new Uint8Array(u.length+1); full.set(u); full[u.length]=F.sum(u,u.length);
    return F.b64(full);
  },
  /* code -> look (without id) or null. slugs = the films this build knows */
  decode(code,slugs){ return FL.look.decodeEx(code,slugs).L||null; },
  /* like decode, but says why it failed: {L} or {err:'bad'|'ver'|'film'} (ver = made by a newer DVLP, film = a film this build does not have) */
  decodeEx(code,slugs){
    const F=FL.look, bad={err:'bad'};
    try{
      if(!/^[A-Za-z0-9_-]{16,400}$/.test(code)) return bad;
      const u=F.unb64(code); if(u.length<13) return bad;
      if(u[0]>F.VER) return F.sum(u,u.length-1)===u[u.length-1]?{err:'ver'}:bad;
      if(u[0]!==F.VER) return bad;
      if(F.sum(u,u.length-1)!==u[u.length-1]) return bad;
      const h=(u[1]<<8)|u[2], film=slugs.find(s=>F.hash16(s)===h); if(!film) return {err:'film'};
      const cl=(v,a,b)=>Math.max(a,Math.min(b,v)), i8=v=>v>127?v-256:v;
      const fl=u[5],sp=u[6]; let p=12;
      const L={film,strength:cl(u[3],0,100),grain:cl(u[4],0,100),leak:cl(u[7],0,100),dust:cl(u[8],0,100),seed:Math.max(1,(u[9]<<16)|(u[10]<<8)|u[11]),
        frame:F.FRAMES[Math.min(F.FRAMES.length-1,sp>>4)]||'none',date:!!(fl&2)};
      const sc=F.SCANS[sp&3]; if(sc&&sc!=='none') L.scan=sc;
      const pv=F.PUSHES[(sp>>2)&3]; if(pv) L.push=pv;
      if(L.date){ const d=(fl>>5)&3; if(d>0&&FL.DATE_FMTS[d]) L.dfmt=FL.DATE_FMTS[d]; }
      if(fl&128) L.deep=true;
      if(fl&1){ L.hal=cl(u[p++],0,100); }
      if(fl&4){ const a=[];for(let i=0;i<7;i++) a.push(i8(u[p++])); L.lt={ev:cl(a[0]*5,-200,200),ct:cl(a[1],-100,100),hi:cl(a[2],-100,100),sh:cl(a[3],-100,100),temp:cl(a[4],-100,100),tint:cl(a[5],-100,100),sat:cl(a[6],-100,100)}; }
      if(fl&8){ L.det={sharp:cl(u[p++],0,100),dn:cl(u[p++],0,100)}; }
      let name=FL.t?FL.t('sh.defName'):'Shared look';
      if(fl&16){ const n=u[p++]; if(n>96||p+n>u.length-1) return bad; name=F.cleanName(new TextDecoder().decode(u.slice(p,p+n)))||name; p+=n; }
      if(p!==u.length-1) return bad;
      L.he=name; return {L};
    }catch(e){ return bad; }
  },
  /* the text a person pasted -> the code candidates in the order to try them: after "look=" first, then every run of code characters (a chat app may break a code over lines or put spaces in it, so neighbouring pieces are joined too), longest first */
  candidates(text){
    let t=String(text||'').replace(/[\u200b-\u200f\u202a-\u202e\u2060-\u2064\ufeff\u00ad]/g,'').replace(/[\u00a0\u2000-\u200a\u202f\u205f\u3000]/g,' ');
    const toks=[],re=/[A-Za-z0-9_-]+/g; let m;
    while((m=re.exec(t))) toks.push({s:m[0],i:m.index,e:m.index+m[0].length});
    const runs=[]; let cur=null;
    for(const k of toks){ if(cur&&/^\s+$/.test(t.slice(cur[cur.length-1].e,k.i))) cur.push(k); else { cur=[k]; runs.push(cur); } }
    const first=[],rest=[],seen=new Set();
    const add=(arr,c)=>{ if(c.length>=16&&c.length<=400&&!seen.has(c)){ seen.add(c); arr.push(c); } };
    const spans=run=>{ const o=[]; for(let a=0;a<run.length&&a<40;a++){ let j=''; for(let b=a;b<run.length&&b<a+12;b++){ j+=run[b].s; o.push(j); } } return o.sort((x,y)=>y.length-x.length); };
    for(const run of runs){
      const i0=run[0].i, pre=t.slice(Math.max(0,i0-5),i0);
      const tgt=/look=$/i.test(pre)?first:rest;
      for(const c of spans(run)) add(tgt,c);
    }
    const byLen=(a,b)=>b.length-a.length;
    return first.sort(byLen).concat(rest.sort(byLen));
  },
  /* anything a person pastes: a bare code, a link, "look=<code>", a whole chat message. -> {L,code} or {err:'bad'|'ver'|'film'} */
  parseEx(text,slugs){
    const F=FL.look; let err='bad';
    for(const c of F.candidates(text)){
      const r=F.decodeEx(c,slugs);
      if(r.L) return {L:r.L,code:c};
      if(r.err==='ver') err='ver'; else if(r.err==='film'&&err==='bad') err='film';
    }
    return {err};
  },
  parse(text,slugs){ return FL.look.parseEx(text,slugs).L||null; },
  link(code){ return FL.look.BASE+'#look='+code; },
  /* draws the QR code of text into canvas cv (white quiet zone of 4 modules, integer module size) */
  qr(text,cv,mod){
    const q=qrcode(0,'M'); q.addData(text); q.make();
    const n=q.getModuleCount(), px=mod||8, size=(n+8)*px; cv.width=size; cv.height=size;
    const x=cv.getContext('2d'); x.fillStyle='#fff'; x.fillRect(0,0,size,size); x.fillStyle='#000';
    for(let r=0;r<n;r++) for(let c=0;c<n;c++) if(q.isDark(r,c)) x.fillRect((c+4)*px,(r+4)*px,px,px);
    return n;
  }
};
