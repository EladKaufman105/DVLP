/* DVLP - licences and credits screen ("רישיונות וקרדיטים"): the list of bundled third-party components, the film-look credit (RawTherapee looks CC BY-SA 4.0; DVLP originals all rights reserved),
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
      what:'לוקים של הפילמים של DVLP (27 מתוך 37), הומרו לטבלאות 32³',
      links:[[RT_URL,'RawPedia'],['https://github.com/cedeber/hald-clut','העתק (mirror) שממנו נלקחו הקבצים']],
      texts:[['CC-BY-SA-4.0.txt','CC BY-SA 4.0 legal code'],['RawTherapee-Film-Simulation-README.txt','README of the collection (credits, disclaimer)'],['DVLP-LUTs-SOURCES.txt','DVLP: sources and changes']]},
    {id:'dvlp-looks',name:'DVLP original looks',ver:'1.4.1',by:'© Elad Kaufman. All rights reserved.',lic:'All rights reserved',
      what:'10 לוקים מקוריים של DVLP (הדמיות חישוביות, בלי נתונים של צד שלישי). מגרסה 1.4.1 כל הזכויות שמורות; עותקים שפורסמו בגרסאות עד 1.4.0 נשארים תחת CC BY-SA 4.0. מספור הגרסאות התחיל מחדש ב-0.1.0 אחרי 1.4.4, וגם גרסאות 0.x כפופות לכך.',links:[],
      texts:[['DVLP-LUTs-SOURCES.txt','DVLP: sources, changes and licence of the looks']]},
    {id:'libraw',name:'LibRaw',ver:'0.22.1',by:'Copyright (C) 2008-2025 LibRaw LLC',lic:'CDDL-1.0 or LGPL-2.1',
      what:'פיתוח RAW. DVLP משתמשת ב-LibRaw לפי רישיון CDDL-1.0 (לחלופין LGPL-2.1), ללא שינוי. קוד המקור המדויק שממנו נבנה ה-WASM:',
      links:[['https://github.com/LibRaw/LibRaw/tree/0.22.1','LibRaw 0.22.1 source (tag 0.22.1)'],['https://github.com/LibRaw/LibRaw/archive/refs/tags/0.22.1.tar.gz','source tarball'],['https://www.libraw.org','libraw.org']],
      texts:[['LibRaw-COPYRIGHT.txt','LibRaw COPYRIGHT'],['LibRaw-CDDL-1.0.txt','CDDL-1.0'],['LibRaw-LGPL-2.1.txt','LGPL-2.1']]},
    {id:'libraw-wasm',name:'libraw-wasm',ver:'1.6.0',by:'ybouane and contributors',lic:'ISC',
      what:'עטיפת WebAssembly סביב LibRaw (הקובץ libraw.wasm שבאפליקציה זהה לחבילה, בלי שינוי)',
      links:[['https://www.npmjs.com/package/libraw-wasm/v/1.6.0','npm: libraw-wasm 1.6.0'],['https://github.com/ybouane/LibRaw-Wasm/tree/v1.6.0','source (tag v1.6.0)']],
      texts:[['ISC-libraw-wasm.txt','ISC']]},
    {id:'lcms',name:'Little CMS (lcms2)',ver:'2.19.1',by:'Copyright (c) 2023 Marti Maria Saguer',lic:'MIT',
      what:'ניהול צבע, מקומפל בתוך ה-WASM',links:[['https://github.com/mm2/Little-CMS/tree/lcms2.19.1','source (tag lcms2.19.1)']],
      texts:[['LittleCMS-MIT.txt','MIT']]},
    {id:'ijg',name:'libjpeg (Independent JPEG Group)',ver:'9',by:'Copyright (C) 1991-2024, Thomas G. Lane, Guido Vollbeding',lic:'IJG License',
      what:'פענוח JPEG בתוך קובצי RAW. This software is based in part on the work of the Independent JPEG Group.',links:[['https://www.ijg.org','ijg.org']],
      texts:[['IJG-libjpeg.txt','IJG License']]},
    {id:'emscripten',name:'Emscripten runtime and musl libc',ver:'',by:'Emscripten authors; musl contributors',lic:'MIT',
      what:'סביבת הריצה וספריית C שמקומפלות בתוך ה-WASM',links:[['https://emscripten.org','emscripten.org'],['https://musl.libc.org','musl.libc.org']],
      texts:[['Emscripten-MIT.txt','Emscripten (MIT / UIUC)'],['musl-MIT.txt','musl COPYRIGHT']]},
    {id:'libcxx',name:'LLVM libc++ / libc++abi',ver:'',by:'LLVM Project contributors',lic:'Apache-2.0 with LLVM Exception',
      what:'ספריית C++ שמקומפלת בתוך ה-WASM',links:[['https://libcxx.llvm.org','libcxx.llvm.org']],
      texts:[['Apache-2.0.txt','Apache-2.0'],['LLVM-exception.txt','LLVM Exception']]},
    {id:'qrcode',name:'qrcode-generator',ver:'1.4.4',by:'Copyright (c) 2009 Kazuhiko Arase',lic:'MIT',
      what:'קודי QR לשיתוף לוקים',links:[['https://github.com/kazuhikoarase/qrcode-generator','github.com/kazuhikoarase/qrcode-generator']],
      texts:[['qrcode-generator-MIT.txt','MIT']]},
    {id:'font-barlow',name:'Barlow Condensed',ver:'',by:'Copyright 2017 The Barlow Project Authors',lic:'SIL OFL 1.1',what:'גופן',links:[['https://github.com/jpt/barlow','github.com/jpt/barlow']],texts:[['OFL-barlowcondensed.txt','SIL Open Font License 1.1']]},
    {id:'font-cousine',name:'Cousine',ver:'',by:'Copyright 2026 The Cousine Project Authors',lic:'SIL OFL 1.1',what:'גופן',links:[['https://github.com/googlefonts/cousine','github.com/googlefonts/cousine']],texts:[['OFL-cousine.txt','SIL Open Font License 1.1']]},
    {id:'font-allo',name:'Allo Hebrew',ver:'1.006',by:'Copyright 2026 Josh Puckett. Portions Copyright (c) 2016 The Inter Project Authors',lic:'SIL OFL 1.1',what:'גופן הממשק',links:[['https://allo.joshpuckett.me','allo.joshpuckett.me']],texts:[['OFL-allohebrew.txt','SIL Open Font License 1.1']]},
    {id:'font-plex',name:'IBM Plex Sans Hebrew',ver:'',by:'Copyright © 2017 IBM Corp. with Reserved Font Name "Plex"',lic:'SIL OFL 1.1',what:'גופן גיבוי',links:[['https://github.com/IBM/plex','github.com/IBM/plex']],texts:[['OFL-ibmplexsanshebrew.txt','SIL Open Font License 1.1']]},
  ];
  const DISCLAIMER_HE='שמות סוגי הפילם מופיעים באפליקציה רק כדי לתאר איזה פילם הלוק מקרב. הלוקים הם קירובים ולא פרופילים רשמיים. כל סימני המסחר שייכים לבעליהם. DVLP אינה קשורה ל-Kodak, Fujifilm, Ilford / Harman, Agfa, Polaroid, CineStill או לבעלי סימנים אחרים, ואינה מאושרת או נתמכת על ידם.';
  const DISCLAIMER_EN='The names of film stocks appear in DVLP for informational purposes only. They serve only to inform the user which film stock a look is designed to approximate. As there is no other way to convey this information than by using the trademarked name, we believe this constitutes fair use. The looks are approximations, not official profiles. DVLP is not affiliated with or endorsed by Kodak, Fujifilm, Ilford / Harman, Agfa, Polaroid, CineStill or any other owner of these trademarks.';
  const FILM_NOTICE='Changes: converted to 32³ LUTs; some adjusted (marked "מכויל").';
  const FILM_NOTICE_HE='שינויים: הוסבו לטבלאות 32×32×32; חלק מהלוקים כויילו (מסומנים באפליקציה "מכויל").';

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
    { const w=el('p',null,c.what); w.dir='auto'; body.appendChild(w); }
    if(c.by){ const p=el('p','lic-by',c.by); p.dir='ltr'; body.appendChild(p); }
    const ls=el('p','lic-links'); c.links.forEach(([h,t])=>ls.appendChild(link(h,t))); body.appendChild(ls);
    c.texts.forEach(([f,l])=>body.appendChild(textBlock(f,l)));
    d.appendChild(body); return d;
  }
  function section(title){ const s=el('section','lic-s'); s.appendChild(el('h3',null,title)); return s; }
  function render(root,films){
    root.textContent='';
    const intro=section('על האפליקציה');
    intro.appendChild(el('p',null,'DVLP עובדת כולה על המכשיר ואינה שולחת תמונות או נתונים לשום מקום. היא נבנתה בעזרת רכיבי קוד פתוח ותוכן חופשי שמפורטים כאן, עם הרישיונות המלאים כפי שפורסמו.'));
    const pp=el('p','lic-links'); pp.appendChild(link(PRIVACY_URL,'מדיניות פרטיות / Privacy policy')); pp.appendChild(link(ISSUES_URL,'יצירת קשר / Contact (GitHub issues)')); intro.appendChild(pp);
    root.appendChild(intro);

    const lk=section('הלוקים של הפילמים');
    const rt=films.filter(f=>f.origin==='rt'), own=films.filter(f=>f.origin!=='rt');
    const cr=el('p',null,'RawTherapee Film Simulation Collection — Pat David, Pavlov Dmitry, Michael Ezra'); cr.dir='ltr'; lk.appendChild(cr);
    const cl=el('p',null,'License (RawTherapee-based looks): CC BY-SA 4.0'); cl.dir='ltr'; cl.id='licRtLic'; lk.appendChild(cl);
    const l1=el('p','lic-links'); l1.appendChild(link(RT_URL,'RawPedia: Film Emulation')); l1.appendChild(link(CC_DEED,'CC BY-SA 4.0')); l1.appendChild(link(CC_CODE,'Legal code')); lk.appendChild(l1);
    const ch=el('p','lic-note',FILM_NOTICE); ch.dir='ltr'; lk.appendChild(ch); lk.appendChild(el('p',null,FILM_NOTICE_HE));
    const a=el('p','lic-list'); a.dir='ltr'; a.id='licRt'; a.textContent=rt.map(f=>f.name+(f.adjusted?' (מכויל)':'')).join(' · '); lk.appendChild(el('h4',null,'מבוססי RawTherapee ('+rt.length+')')); lk.appendChild(a);
    lk.appendChild(el('h4',null,'לוקים מקוריים ('+own.length+')'));
    const b=el('p','lic-list'); b.dir='ltr'; b.id='licOwn'; b.textContent=own.map(f=>f.name+(f.adjusted?' (מכויל)':'')).join(' · '); lk.appendChild(b);
    const oc=el('p',null,'© Elad Kaufman. All rights reserved.'); oc.dir='ltr'; oc.id='licOwnLic'; lk.appendChild(oc); lk.appendChild(el('p',null,'הדמיות חישוביות שנכתבו עבור האפליקציה, בלי נתונים מקבצי LUT או מתמונות של אחרים. מגרסה 1.4.1 כל הזכויות שמורות. גרסאות קודמות (עד 1.4.0) פורסמו תחת CC BY-SA 4.0 והעותקים שלהן נשארים תחת הרישיון הזה. מספור הגרסאות התחיל מחדש ב-0.1.0 אחרי 1.4.4, וגם גרסאות 0.x כפופות לכך.'));
    root.appendChild(lk);

    const cs=section('רכיבים של צד שלישי');
    COMPONENTS.forEach(c=>cs.appendChild(component(c)));
    root.appendChild(cs);

    const tm=section('סימני מסחר / Trademarks');
    tm.appendChild(el('p',null,DISCLAIMER_HE));
    const en=el('p',null,DISCLAIMER_EN); en.dir='ltr'; tm.appendChild(en);
    root.appendChild(tm);
    const full=el('p','lic-links'); full.appendChild(link('https://github.com/EladKaufman105/DVLP/blob/main/THIRD_PARTY_NOTICES.md','THIRD_PARTY_NOTICES.md')); root.appendChild(full);
  }
  return {COMPONENTS,PRIVACY_URL,render,DISCLAIMER_EN,DISCLAIMER_HE};
})();
