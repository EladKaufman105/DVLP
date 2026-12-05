/* DVLP - looks (one-tap recipes: film + strength + grain + halation + effects). Names are neutral Hebrew; film names stay Latin.
   Saved looks live in localStorage (max 20), always inside try/catch. */
window.FL=window.FL||{};
FL.LOOKS=[
 {id:'b-summer',he:'קיץ 98',film:'fuji-superia-400',grain:40,leak:35,seed:7,date:true},
 {id:'b-night',he:'לילה בעיר',film:'cinestill-800t-style',grain:45,hal:45},
 {id:'b-dispo',he:'דיספוזבל',film:'kodak-gold-200-style',grain:55,leak:55,dust:25,seed:12,date:true},
 {id:'b-polaroid',he:'פולארויד',film:'polaroid-px-70',grain:30,frame:'polaroid'},
 {id:'b-kodachrome',he:'קודאכרום',film:'kodak-kodachrome-64',grain:30,frame:'neg35'},
 {id:'b-street',he:'רחוב',film:'kodak-tri-x-400',grain:65,dust:15},
 {id:'b-portrait',he:'פורטרט',film:'kodak-portra-400',grain:20,strength:85},
 {id:'b-slide',he:'שקופית',film:'fuji-velvia-50',grain:15},
 {id:'b-cinema',he:'סינמה',film:'kodak-portra-800',grain:40,strength:90,hal:20},
 {id:'b-soft',he:'אפור עדין',film:'ilford-hp5-plus-400',grain:30,strength:85}
];
FL.LOOKS_KEY='filmlab.looks.v1'; FL.LOOKS_MAX=20;
/* films removed from the app (no licence): saved looks that used them are remapped to a similar film */
FL.FILM_REMAP={'fujifilm-pro-neg-std':'fuji-400h','fujifilm-pro-neg-hi':'fuji-superia-400','fujifilm-classic-chrome':'fuji-astia-100f'};
FL.loadLooks=function(){
  try{ const a=JSON.parse(localStorage.getItem(FL.LOOKS_KEY)||'[]'); return Array.isArray(a)?a.filter(o=>o&&typeof o.id==='string'&&typeof o.he==='string'&&typeof o.film==='string').slice(0,FL.LOOKS_MAX).map(o=>FL.FILM_REMAP[o.film]?Object.assign({},o,{film:FL.FILM_REMAP[o.film]}):o):[]; }catch(e){ return []; }
};
FL.saveLooks=function(a){ try{ localStorage.setItem(FL.LOOKS_KEY,JSON.stringify(a.slice(0,FL.LOOKS_MAX))); return true; }catch(e){ return false; } };
