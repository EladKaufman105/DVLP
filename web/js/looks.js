/* DVLP - looks (one-tap recipes: film + strength + grain + halation + effects). Built-in names: he (Hebrew) and en (English); film names stay Latin. Saved looks keep the name the user typed (he field).
   Saved looks live in localStorage (max 20), always inside try/catch. */
window.FL=window.FL||{};
FL.LOOKS=[
 {id:'b-summer',he:'קיץ 98',en:'Summer 98',film:'fuji-superia-400',grain:40,leak:35,seed:7,date:true},
 {id:'b-night',he:'לילה בעיר',en:'City night',film:'cinestill-800t-style',grain:45,hal:45},
 {id:'b-dispo',he:'דיספוזבל',en:'Disposable',film:'kodak-gold-200-style',grain:55,leak:55,dust:25,seed:12,date:true},
 {id:'b-polaroid',he:'רגע מיידי',en:'Instant moment',film:'polaroid-px-70',grain:30,frame:'polaroid'},
 {id:'b-kodachrome',he:'שקופית קלאסית',en:'Classic slide',film:'kodak-kodachrome-64',grain:30,frame:'neg35'},
 {id:'b-street',he:'רחוב',en:'Street',film:'kodak-tri-x-400',grain:65,dust:15},
 {id:'b-portrait',he:'פורטרט',en:'Portrait',film:'kodak-portra-400',grain:20,strength:85},
 {id:'b-slide',he:'שקופית',en:'Slide',film:'fuji-velvia-50',grain:15},
 {id:'b-cinema',he:'סינמה',en:'Cinema',film:'kodak-portra-800',grain:40,strength:90,hal:20},
 {id:'b-soft',he:'אפור עדין',en:'Soft grey',film:'ilford-hp5-plus-400',grain:30,strength:85},
 {id:'b-blue',he:'שעה כחולה',en:'Blue hour',film:'kodak-vision3-500t-style',grain:38,strength:90},
 {id:'b-instax',he:'כרטיס מיני',en:'Mini card',film:'fujifilm-instax-mini-style',grain:18,frame:'instax'},
 {id:'b-daily',he:'יום יום',en:'Everyday',film:'kodak-ultramax-400-style',grain:30,strength:90},
 {id:'b-xp2',he:'שחור-לבן רך',en:'Soft B&W',film:'ilford-xp2-super',grain:28,strength:90}
];
FL.LOOKS_KEY='dvlp.looks.v1'; FL.LOOKS_MAX=20;
/* films that leave the app: saved looks that used them are remapped to a similar film. Empty now (the three Fuji camera sims are back as original "Style" looks under their old slugs). */
FL.FILM_REMAP={};
/* storage keys moved from filmlab.* to dvlp.*: copy once, keep the old keys for one version (so an older build still finds its data) */
FL.KEY_MIGRATION=[['filmlab.v1','dvlp.v1'],['filmlab.fav.v1','dvlp.fav.v1'],['filmlab.looks.v1','dvlp.looks.v1'],['filmlab.seen.hold','dvlp.seen.hold'],['filmlab.seen.reel','dvlp.seen.reel']];
FL.migrateKeys=function(){
  try{
    if(localStorage.getItem('dvlp.migrated')==='1') return false;
    for(const [o,n] of FL.KEY_MIGRATION){ const v=localStorage.getItem(o); if(v!==null&&localStorage.getItem(n)===null) localStorage.setItem(n,v); }
    localStorage.setItem('dvlp.migrated','1'); return true;
  }catch(e){ return false; }
};
FL.loadLooks=function(){
  try{ const a=JSON.parse(localStorage.getItem(FL.LOOKS_KEY)||'[]'); return Array.isArray(a)?a.filter(o=>o&&typeof o.id==='string'&&typeof o.he==='string'&&typeof o.film==='string').slice(0,FL.LOOKS_MAX).map(o=>FL.FILM_REMAP[o.film]?Object.assign({},o,{film:FL.FILM_REMAP[o.film]}):o):[]; }catch(e){ return []; }
};
FL.saveLooks=function(a){ try{ localStorage.setItem(FL.LOOKS_KEY,JSON.stringify(a.slice(0,FL.LOOKS_MAX))); return true; }catch(e){ return false; } };

/* the name shown for a look: built-ins have an English name, saved / imported looks show what the user typed */
FL.lookName=function(L){ return (L&&FL.lang==='en'&&L.en)?L.en:(L&&L.he)||''; };
