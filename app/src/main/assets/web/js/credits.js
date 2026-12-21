/* DVLP - licences and credits screen ("Licences and credits"): the list of bundled third-party components, the film-look credit (RawTherapee looks CC BY-SA 4.0; DVLP originals all rights reserved),
   the trademark disclaimer. Licence texts are the files in licenses/ (English, as published), loaded only when a section is opened.
   FL.credits.COMPONENTS is the single list: tests check that every bundled component appears in it and has its licence file. */
window.FL=window.FL||{};
FL.credits=(function(){
  const PRIVACY_URL='https://eladkaufman105.github.io/DVLP/privacy.html';
  const ISSUES_URL='https://github.com/EladKaufman105/DVLP/issues';
  const RT_URL='https://rawpedia.rawtherapee.com/Film_Emulation';
  const CC_DEED='https://creativecommons.org/licenses/by-sa/4.0/';
  const CC_CODE='https://creativecommons.org/licenses/by-sa/4.0/legalcode';
  const COMPONENTS=[
    {id:'film-looks',name:'RawTherapee Film Simulation Collection',ver:'2015-09-20',by:'Pat David, Pavlov Dmitry, Michael Ezra',lic:'CC BY-SA 4.0',
      what:'lic.c.film',
      links:[[RT_URL,'RawPedia'],['https://github.com/cedeber/hald-clut','lic.c.mirror']],
      texts:[['CC-BY-SA-4.0.txt','CC BY-SA 4.0 legal code'],['RawTherapee-Film-Simulation-README.txt','README of the collection (credits, disclaimer)'],['DVLP-LUTs-SOURCES.txt','DVLP: sources and changes']]},
    {id:'dvlp-looks',name:'DVLP original looks',ver:'1.4.1',by:'© Elad Kaufman. All rights reserved.',lic:'All rights reserved',
      what:'lic.c.own',links:[],
      texts:[['DVLP-LUTs-SOURCES.txt','DVLP: sources, changes and licence of the looks']]},
    {id:'libraw',name:'LibRaw',ver:'0.22.1',by:'Copyright (C) 2008-2025 LibRaw LLC',lic:'CDDL-1.0 or LGPL-2.1',
      what:'lic.c.libraw',
      links:[['https://github.com/LibRaw/LibRaw/tree/0.22.1','LibRaw 0.22.1 source (tag 0.22.1)'],['https://github.com/LibRaw/LibRaw/archive/refs/tags/0.22.1.tar.gz','source tarball'],['https://www.libraw.org','libraw.org']],
      texts:[['LibRaw-COPYRIGHT.txt','LibRaw COPYRIGHT'],['LibRaw-CDDL-1.0.txt','CDDL-1.0'],['LibRaw-LGPL-2.1.txt','LGPL-2.1']]},
    {id:'libraw-wasm',name:'libraw-wasm',ver:'1.6.0',by:'ybouane and contributors',lic:'ISC',
      what:'lic.c.wasm',
      links:[['https://www.npmjs.com/package/libraw-wasm/v/1.6.0','npm: libraw-wasm 1.6.0'],['https://github.com/ybouane/LibRaw-Wasm/tree/v1.6.0','source (tag v1.6.0)']],
      texts:[['ISC-libraw-wasm.txt','ISC']]},
    {id:'lcms',name:'Little CMS (lcms2)',ver:'2.19.1',by:'Copyright (c) 2023 Marti Maria Saguer',lic:'MIT',
      what:'lic.c.lcms',links:[['https://github.com/mm2/Little-CMS/tree/lcms2.19.1','source (tag lcms2.19.1)']],
      texts:[['LittleCMS-MIT.txt','MIT']]},
    {id:'ijg',name:'libjpeg (Independent JPEG Group)',ver:'9',by:'Copyright (C) 1991-2024, Thomas G. Lane, Guido Vollbeding',lic:'IJG License',
      what:'lic.c.jpeg',notice:'This software is based in part on the work of the Independent JPEG Group.',links:[['https://www.ijg.org','ijg.org']],
      texts:[['IJG-libjpeg.txt','IJG License']]},
    {id:'emscripten',name:'Emscripten runtime and musl libc',ver:'',by:'Emscripten authors; musl contributors',lic:'MIT',
      what:'lic.c.rt',links:[['https://emscripten.org','emscripten.org'],['https://musl.libc.org','musl.libc.org']],
      texts:[['Emscripten-MIT.txt','Emscripten (MIT / UIUC)'],['musl-MIT.txt','musl COPYRIGHT']]},
    {id:'libcxx',name:'LLVM libc++ / libc++abi',ver:'',by:'LLVM Project contributors',lic:'Apache-2.0 with LLVM Exception',
      what:'lic.c.cxx',links:[['https://libcxx.llvm.org','libcxx.llvm.org']],
      texts:[['Apache-2.0.txt','Apache-2.0'],['LLVM-exception.txt','LLVM Exception']]},
    {id:'qrcode',name:'qrcode-generator',ver:'1.4.4',by:'Copyright (c) 2009 Kazuhiko Arase',lic:'MIT',
      what:'lic.c.qr',links:[['https://github.com/kazuhikoarase/qrcode-generator','github.com/kazuhikoarase/qrcode-generator']],
      texts:[['qrcode-generator-MIT.txt','MIT']]},
    {id:'deep-process',name:'Spectral film profiles (Deep process)',ver:'0.3.4',by:'Andrea Volpato. Modified by DVLP: exposure calibration and black/white normalisation.',lic:'CC BY-SA 4.0',
      what:'lic.c.deep',links:[['https://github.com/andreavolpato/spektrafilm','github.com/andreavolpato/spektrafilm']],
      texts:[['Deep-process-NOTICE.txt','Notice, attribution and changes'],['Deep-process-SPEKTRAFILM_LICENSE.txt','Licence of the profiles and LUTs (as published)']]},
    {id:'font-barlow',name:'Barlow Condensed',ver:'',by:'Copyright 2017 The Barlow Project Authors',lic:'SIL OFL 1.1',what:'lic.c.font',links:[['https://github.com/jpt/barlow','github.com/jpt/barlow']],texts:[['OFL-barlowcondensed.txt','SIL Open Font License 1.1']]},
    {id:'font-cousine',name:'Cousine',ver:'',by:'Copyright 2026 The Cousine Project Authors',lic:'SIL OFL 1.1',what:'lic.c.font',links:[['https://github.com/googlefonts/cousine','github.com/googlefonts/cousine']],texts:[['OFL-cousine.txt','SIL Open Font License 1.1']]},
    {id:'font-allo',name:'Allo Hebrew',ver:'1.006',by:'Copyright 2026 Josh Puckett. Portions Copyright (c) 2016 The Inter Project Authors',lic:'SIL OFL 1.1',what:'lic.c.fontUi',links:[['https://allo.joshpuckett.me','allo.joshpuckett.me']],texts:[['OFL-allohebrew.txt','SIL Open Font License 1.1']]},
    {id:'font-plex',name:'IBM Plex Sans Hebrew',ver:'',by:'Copyright © 2017 IBM Corp. with Reserved Font Name "Plex"',lic:'SIL OFL 1.1',what:'lic.c.fontBackup',links:[['https://github.com/IBM/plex','github.com/IBM/plex']],texts:[['OFL-ibmplexsanshebrew.txt','SIL Open Font License 1.1']]},
  ];
  /* the Hebrew disclaimer and notice live in the dictionary (js/i18n.js: lic.disc, lic.notice); the English text below is the legal one and is always shown */
  const DISCLAIMER_EN='The names of film stocks appear in DVLP for informational purposes only. They serve only to inform the user which film stock a look is designed to approximate. As there is no other way to convey this information than by using the trademarked name, we believe this constitutes fair use. The looks are approximations, not official profiles. DVLP is not affiliated with or endorsed by Kodak, Fujifilm, Ilford / Harman, Agfa, Polaroid, CineStill or any other owner of these trademarks.';

  function el(tag,cls,txt){ const e=document.createElement(tag); if(cls) e.className=cls; if(txt!=null) e.textContent=txt; return e; }
  function link(href,txt){ const a=el('a',null,txt); a.href=href; a.target='_blank'; a.rel='noopener noreferrer'; a.dir='ltr'; return a; }
  function textBlock(file,label){
    const d=el('details','lic-t'); d.appendChild(el('summary',null,label)); d.dir='ltr';
    const pre=el('pre',null,'…'); d.appendChild(pre);
    let done=false;
    d.addEventListener('toggle',async()=>{
      if(!d.open||done) return; done=true;
      try{ const r=await fetch('licenses/'+file); if(!r.ok) throw new Error(r.status); pre.textContent=await r.text(); }
      catch(e){ done=false; pre.textContent='Could not load licenses/'+file+'. The text is also in the project repository: https://github.com/EladKaufman105/DVLP/tree/main/web/licenses'; }
    });
    return d;
  }
  function component(c){
    const d=el('details','lic-c'); const s=el('summary');
    s.appendChild(el('b',null,c.name+(c.ver?' '+c.ver:''))); s.appendChild(el('span','lic-l',c.lic)); d.appendChild(s);
    const body=el('div','lic-b');
    { const w=el('p',null,FL.t(c.what)); w.dir='auto'; body.appendChild(w); }
    if(c.notice){ const n=el('p',null,c.notice); n.dir='ltr'; body.appendChild(n); }   /* required wording, English as published */
    if(c.by){ const p=el('p','lic-by',c.by); p.dir='ltr'; body.appendChild(p); }
    const ls=el('p','lic-links'); c.links.forEach(([h,t])=>ls.appendChild(link(h,/^lic\./.test(t)?FL.t(t):t))); body.appendChild(ls);
    c.texts.forEach(([f,l])=>body.appendChild(textBlock(f,l)));
    d.appendChild(body); return d;
  }
  function section(title){ const s=el('section','lic-s'); s.appendChild(el('h3',null,title)); return s; }
  function render(root,films){
    root.textContent='';
    const T=FL.t, he=FL.lang==='he';
    const intro=section(T('lic.about'));
    intro.appendChild(el('p',null,T('lic.aboutP')));
    const pp=el('p','lic-links'); pp.appendChild(link(PRIVACY_URL,T('lic.privacy'))); pp.appendChild(link(ISSUES_URL,T('lic.contact'))); intro.appendChild(pp);
    root.appendChild(intro);

    const lk=section(T('lic.looks'));
    const rt=films.filter(f=>f.origin==='rt'), own=films.filter(f=>f.origin!=='rt');
    const cr=el('p',null,'RawTherapee Film Simulation Collection — Pat David, Pavlov Dmitry, Michael Ezra'); cr.dir='ltr'; lk.appendChild(cr);
    const cl=el('p',null,'License (RawTherapee-based looks): CC BY-SA 4.0'); cl.dir='ltr'; cl.id='licRtLic'; lk.appendChild(cl);
    const l1=el('p','lic-links'); l1.appendChild(link(RT_URL,'RawPedia: Film Emulation')); l1.appendChild(link(CC_DEED,'CC BY-SA 4.0')); l1.appendChild(link(CC_CODE,'Legal code')); lk.appendChild(l1);
    const ch=el('p','lic-note',T('lic.noticeEn')); ch.dir='ltr'; lk.appendChild(ch); if(he) lk.appendChild(el('p',null,T('lic.notice')));
    const a=el('p','lic-list'); a.dir='ltr'; a.id='licRt'; a.textContent=rt.map(f=>f.name+(f.adjusted?T('lic.cal'):'')).join(' · '); lk.appendChild(el('h4',null,T('lic.rtH',{n:rt.length}))); lk.appendChild(a);
    lk.appendChild(el('h4',null,T('lic.ownH',{n:own.length})));
    const b=el('p','lic-list'); b.dir='ltr'; b.id='licOwn'; b.textContent=own.map(f=>f.name+(f.adjusted?T('lic.cal'):'')).join(' · '); lk.appendChild(b);
    const oc=el('p',null,'© Elad Kaufman. All rights reserved.'); oc.dir='ltr'; oc.id='licOwnLic'; lk.appendChild(oc); lk.appendChild(el('p',null,T('lic.own')));
    root.appendChild(lk);

    const cs=section(T('lic.third'));
    COMPONENTS.forEach(c=>cs.appendChild(component(c)));
    root.appendChild(cs);

    const tm=section(T('lic.tm'));
    if(he) tm.appendChild(el('p',null,T('lic.disc')));
    const en=el('p',null,DISCLAIMER_EN); en.dir='ltr'; tm.appendChild(en);
    root.appendChild(tm);
    const full=el('p','lic-links'); full.appendChild(link('https://github.com/EladKaufman105/DVLP/blob/main/THIRD_PARTY_NOTICES.md','THIRD_PARTY_NOTICES.md')); root.appendChild(full);
  }
  return {COMPONENTS,PRIVACY_URL,render,DISCLAIMER_EN};
})();
