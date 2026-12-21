/* DVLP - the roll: every print leaves an entry in IndexedDB - a small thumbnail, the full recipe and, for single photos, optionally the source file.
   Two stores: entries (small, kept) and srcs (the source files, keyed by content hash, evicted first, least recently used first).
   Everything is async and guarded: where IndexedDB is missing or refuses (a sandboxed artifact, a private window) available() resolves false and the app hides the roll. */
window.FL=window.FL||{};

/* recipe <-> compact code: the look code (lookcode.js) + "~" + the crop, so a short string carries the whole print */
FL.rcode={
  /* r = a recipe (recipeNow()); withCrop false = the plain look code (shareable as a link) */
  encode(r,withCrop){
    const L={he:'',film:r.film,strength:r.strength,grain:r.grain,leak:r.leak,dust:r.dust,seed:r.seed,frame:r.frame,date:!!r.date};
    if(r.date) L.dfmt=r.dfmt;
    if(r.halT) L.hal=r.hal;
    if(r.scan&&r.scan!=='none') L.scan=r.scan;
    if(r.push) L.push=r.push;
    if(r.deep) L.deep=true;
    if(!FL.ltIsDef(r.lt)) L.lt=Object.assign({},r.lt);
    if(!FL.detIsDef(r.det)) L.det=Object.assign({},r.det);
    let code=FL.look.encode(L);
    if(withCrop!==false&&!FL.cropIsId(r.crop)){
      const c=FL.cropClean(r.crop), f=n=>String(+n.toFixed(3));
      code+='~'+FL.look.b64(new TextEncoder().encode([c.a,c.sw?1:0,c.q,c.fl?1:0,f(c.ang),f(c.px),f(c.py),f(c.z)].join(',')));
    }
    return code;
  },
  /* code -> a recipe (same shape as recipeNow) or null */
  decode(text,slugs){
    try{
      const parts=String(text||'').trim().split('~'), L=FL.look.decode(parts[0],slugs); if(!L) return null;
      let crop=FL.cropDef();
      if(parts[1]){
        const a=new TextDecoder().decode(FL.look.unb64(parts[1])).split(',');
        crop=FL.cropClean({a:a[0],sw:a[1]==='1',q:+a[2],fl:a[3]==='1',ang:+a[4],px:+a[5],py:+a[6],z:+a[7]});
      }
      return {v:1,film:L.film,strength:L.strength,grain:L.grain,grainT:true,hal:L.hal==null?0:L.hal,halT:L.hal!=null,scan:L.scan||'none',push:L.push||0,deep:!!L.deep,
        leak:L.leak,dust:L.dust,seed:L.seed,frame:L.frame,date:!!L.date,dfmt:L.dfmt||FL.DATE_FMTS[0],lt:FL.ltClean(L.lt),det:FL.detClean(L.det),crop};
    }catch(e){ return null; }
  }
};

FL.roll=(function(){
  const DBN='dvlp-roll', MB=1048576;
  const K={src:'dvlp.roll.src',raw:'dvlp.roll.raw',xmp:'dvlp.roll.xmp',persist:'dvlp.roll.persist',seq:'dvlp.roll.seq'};
  const ls=(k)=>{ try{ return localStorage.getItem(k); }catch(e){ return null; } };
  const lsw=(k,v)=>{ try{ localStorage.setItem(k,v); }catch(e){} };
  let dbp=null,dead=false;
  function open(){
    if(dbp) return dbp;
    if(dead) return Promise.reject(new Error('noidb'));
    dbp=new Promise((res,rej)=>{
      let r;
      try{ if(typeof indexedDB==='undefined'||!indexedDB) throw new Error('noidb'); r=indexedDB.open(DBN,1); }catch(e){ rej(e); return; }
      r.onupgradeneeded=()=>{
        const d=r.result, e=d.createObjectStore('entries',{keyPath:'id'});
        e.createIndex('t','t'); e.createIndex('hash','hash');
        d.createObjectStore('srcs',{keyPath:'hash'});
      };
      r.onsuccess=()=>{ const d=r.result; d.onversionchange=()=>{ try{ d.close(); }catch(e){} dbp=null; }; res(d); };
      r.onerror=()=>rej(r.error||new Error('idb'));
      r.onblocked=()=>rej(new Error('blocked'));
    });
    dbp.catch(()=>{ dead=true; dbp=null; });
    return dbp;
  }
  /* one transaction; fn(tx) may return a request, a value or an array of requests; resolves with their results when the transaction completes */
  function tx(stores,mode,fn){
    return open().then(db=>new Promise((res,rej)=>{
      let t,out; try{ t=db.transaction(stores,mode); }catch(e){ rej(e); return; }
      t.oncomplete=()=>res(Array.isArray(out)?out.map(x=>x&&x.result!==undefined&&typeof IDBRequest!=='undefined'&&x instanceof IDBRequest?x.result:x):(out&&typeof IDBRequest!=='undefined'&&out instanceof IDBRequest?out.result:out));
      t.onerror=()=>rej(t.error||new Error('tx')); t.onabort=()=>rej(t.error||new Error('abort'));
      try{ out=fn(t); }catch(e){ try{ t.abort(); }catch(_){} rej(e); }
    }));
  }
  const R={
    K,
    available(){ return open().then(()=>true,()=>false); },
    /* ---- settings (per device) ---- */
    cfg(){ return {src:ls(K.src)!=='0',raw:ls(K.raw)==='1',xmp:ls(K.xmp)!=='0'}; },
    setCfg(k,v){ lsw(K[k],v?'1':'0'); },
    SRC_MAX:12*MB,
    capOverride:null,
    async capBytes(){
      if(R.capOverride!=null) return R.capOverride;
      let cap=500*MB;
      try{ if(navigator.storage&&navigator.storage.estimate){ const e=await navigator.storage.estimate(); if(e&&e.quota) cap=Math.min(cap,Math.max(50*MB,Math.floor(e.quota*.3))); } }catch(e){}
      return cap;
    },
    persist(){ try{ if(ls(K.persist)||!(navigator.storage&&navigator.storage.persist)) return; lsw(K.persist,'1'); navigator.storage.persist().catch(()=>{}); }catch(e){} },
    newId(){ return Date.now().toString(36)+Math.floor(Math.random()*46656).toString(36).padStart(3,'0'); },
    nextSeq(){ const n=(parseInt(ls(K.seq),10)||0)+1; lsw(K.seq,String(n)); return n; },
    /* ---- thumbnails: source = Blob or canvas; longest side 360 (720 for very wide strips), WebP where the browser can, else JPEG ---- */
    async thumb(src){
      let bmp=null,w,h;
      if(src instanceof Blob){ bmp=await createImageBitmap(src); w=bmp.width; h=bmp.height; } else { w=src.width; h=src.height; }
      const ar=w/h, long=Math.max(ar,1/ar)>2.2?720:360, k=Math.min(1,long/Math.max(w,h)), tw=Math.max(1,Math.round(w*k)), th=Math.max(1,Math.round(h*k));
      const c=document.createElement('canvas'); c.width=tw; c.height=th;
      const x=c.getContext('2d'); x.imageSmoothingQuality='high'; x.drawImage(bmp||src,0,0,tw,th); if(bmp&&bmp.close) bmp.close();
      let b=await new Promise(r=>c.toBlob(r,'image/webp',.8));
      if(!b||b.type!=='image/webp') b=await new Promise(r=>c.toBlob(r,'image/jpeg',.82));
      return {blob:b,w:tw,h:th};
    },
    /* ---- entries ---- */
    /* e = entry, src = {hash,blob,name,type,lastModified,size,raw} or null. Writes both, then trims to the cap. */
    async add(e,src){
      await tx(['entries','srcs'],'readwrite',t=>{
        if(src){
          const st=t.objectStore('srcs'), g=st.get(src.hash);
          g.onsuccess=()=>{ if(g.result){ const o=g.result; o.t=Date.now(); st.put(o); } else st.put(Object.assign({t:Date.now()},src)); };
        }
        t.objectStore('entries').put(e);
      });
      await R.enforce();
      return e.id;
    },
    list(){ return tx('entries','readonly',t=>t.objectStore('entries').getAll()).then(a=>(a||[]).sort((x,y)=>y.t-x.t)); },
    get(id){ return tx('entries','readonly',t=>t.objectStore('entries').get(id)); },
    count(){ return tx('entries','readonly',t=>t.objectStore('entries').count()); },
    /* the source of an entry (touches it for the LRU) or null */
    async getSrc(hash){
      if(!hash) return null;
      const s=await tx('srcs','readonly',t=>t.objectStore('srcs').get(hash));
      if(s) tx('srcs','readwrite',t=>{ const st=t.objectStore('srcs'),g=st.get(hash); g.onsuccess=()=>{ if(g.result){ g.result.t=Date.now(); st.put(g.result); } }; }).catch(()=>{});
      return s||null;
    },
    /* an entry whose original source is still stored: for a DVLP JPEG that names its source hash */
    async findOriginal(hash){
      if(!hash) return null;
      const es=await tx('entries','readonly',t=>t.objectStore('entries').index('hash').getAll(hash));
      const e=(es||[]).sort((a,b)=>b.t-a.t).find(x=>x.hasSrc); if(!e) return null;
      const s=await R.getSrc(hash); return s?{entry:e,src:s}:null;
    },
    /* delete entries (and sources nobody else uses); resolves with a snapshot that restore() can put back */
    async remove(ids){
      const snap={entries:[],srcs:[]}; const ids_=new Set(ids);
      await tx(['entries','srcs'],'readwrite',t=>{
        const es=t.objectStore('entries'), ss=t.objectStore('srcs'), all=es.getAll();
        all.onsuccess=()=>{
          const rows=all.result||[], gone=rows.filter(e=>ids_.has(e.id)), keep=rows.filter(e=>!ids_.has(e.id));
          gone.forEach(e=>{ snap.entries.push(e); es.delete(e.id); });
          const used=new Set(keep.map(e=>e.hash));
          [...new Set(gone.map(e=>e.hash))].forEach(h=>{ if(h&&!used.has(h)){ const g=ss.get(h); g.onsuccess=()=>{ if(g.result){ snap.srcs.push(g.result); ss.delete(h); } }; } });
        };
      });
      return snap;
    },
    async restore(snap){
      if(!snap) return;
      await tx(['entries','srcs'],'readwrite',t=>{ snap.srcs.forEach(s=>t.objectStore('srcs').put(s)); snap.entries.forEach(e=>t.objectStore('entries').put(e)); });
    },
    async putEntries(a){ if(!a.length) return; await tx('entries','readwrite',t=>{ a.forEach(e=>t.objectStore('entries').put(e)); }); },
    async clear(sourcesOnly){
      await tx(['entries','srcs'],'readwrite',t=>{
        const es=t.objectStore('entries'); t.objectStore('srcs').clear();
        if(sourcesOnly){ const c=es.openCursor(); c.onsuccess=()=>{ const cur=c.result; if(cur){ const v=cur.value; if(v.hasSrc){ v.hasSrc=false; cur.update(v); } cur.continue(); } }; }
        else es.clear();
      });
    },
    async stats(){
      const [es,ss]=await tx(['entries','srcs'],'readonly',t=>[t.objectStore('entries').getAll(),t.objectStore('srcs').getAll()]);
      let tb=0,sb=0; (es||[]).forEach(e=>{ tb+=e.tsz||0; }); (ss||[]).forEach(s=>{ sb+=s.size||0; });
      return {count:(es||[]).length,thumbBytes:tb,srcBytes:sb,srcCount:(ss||[]).length,total:tb+sb};
    },
    /* keep the total under the cap: the sources go first (least recently used first; their entries keep thumbnail + recipe), only then the oldest entries */
    async enforce(){
      let cap; try{ cap=await R.capBytes(); }catch(e){ return null; }
      const [es,ss]=await tx(['entries','srcs'],'readonly',t=>[t.objectStore('entries').getAll(),t.objectStore('srcs').getAll()]);
      const rows=es||[], srcs=(ss||[]).sort((a,b)=>a.t-b.t);
      let total=0; rows.forEach(e=>{ total+=e.tsz||0; }); srcs.forEach(x=>{ total+=x.size||0; });
      if(total<=cap) return {evicted:0,dropped:0};
      let over=total-cap, evicted=0, dropped=0; const gone=new Set(), del=[];
      for(const x of srcs){ if(over<=0) break; gone.add(x.hash); over-=x.size||0; evicted++; }
      const put=rows.filter(e=>e.hasSrc&&gone.has(e.hash));
      if(over>0){ for(const e of rows.slice().sort((a,b)=>a.t-b.t)){ if(over<=0) break; del.push(e.id); over-=e.tsz||0; dropped++; } }
      await tx(['entries','srcs'],'readwrite',t=>{
        const e_=t.objectStore('entries'), s_=t.objectStore('srcs');
        gone.forEach(h=>s_.delete(h));
        put.forEach(e=>{ if(!del.includes(e.id)){ e.hasSrc=false; e_.put(e); } });
        del.forEach(id=>e_.delete(id));
      });
      return {evicted,dropped};
    }
  };
  return R;
})();
