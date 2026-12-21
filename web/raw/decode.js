/* Film Lab RAW decoder wrapper (runs in raw/worker.js, or on the main thread as a fallback).
   LibRaw (LGPL-2.1 / CDDL-1.0) compiled to WASM, from npm "libraw-wasm" 1.6.0 (ISC wrapper).
   The wasm binary is embedded as base64 in wasm.js so it travels as a plain .js file (no .wasm MIME needed).
   Output: demosaiced 16-bit RGB, as-shot white balance, camera matrix -> sRGB primaries, orientation applied,
   encoded with LibRaw's fixed Rec.709-style curve (the page linearises it on the GPU). */
import factory from './libraw.js';
import b64 from './wasm.js';

let modP = null;
function getMod() {
  if (!modP) {
    const bin = atob(b64), u8 = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) u8[i] = bin.charCodeAt(i);
    modP = factory({ wasmBinary: u8 });
  }
  return modP;
}
const tick = () => new Promise(r => setTimeout(r, 0));
const BASE = { useCameraWb: true, outputBps: 16, outputColor: 1, noAutoBright: true, useCameraMatrix: 1, userQual: 2, highlight: 0 };

/* LibRaw's gamma curve (power 2.222, toe slope 4.5): encoded -> linear */
function dec(y) { return y < 0.0812257 ? y / 4.5 : Math.pow((y + 0.0992578) / 1.0992578, 2.222); }

/* opt: {cap: max long edge in px, maxMP: above this decode at half size} ; stage(name) reports progress */
export async function decodeRaw(buf, opt, stage) {
  opt = opt || {}; stage = stage || (() => {});
  const cap = opt.cap || 8192, maxMP = opt.maxMP || 28;
  stage('init'); await tick();
  const M = await getMod();
  const u8 = new Uint8Array(buf);
  let lr = new M.LibRaw();
  stage('open'); await tick();
  await lr.open(u8, BASE);
  const m0 = lr.metadata(false);
  const rw = m0.width || m0.raw_width, rh = m0.height || m0.raw_height;
  const half = rw * rh > maxMP * 1e6 || Math.max(rw, rh) > cap;
  if (half) { try { lr.delete && lr.delete(); } catch (e) {} lr = new M.LibRaw(); await lr.open(u8, Object.assign({ halfSize: true }, BASE)); }
  const meta = lr.metadata(true);
  stage('develop'); await tick();
  const im = lr.imageData();
  stage('stats'); await tick();
  const data = im.data instanceof Uint16Array ? im.data : new Uint16Array(im.data.buffer, im.data.byteOffset, im.data.length);
  const w = im.width, h = im.height;
  if (im.colors !== 3 || im.bits !== 16) throw new Error('unexpected output ' + im.colors + 'x' + im.bits);
  // luminance histogram on a subsample (encoded domain, 1024 bins)
  const hist = new Uint32Array(1024), n = w * h; let tot = 0;
  for (let i = 0; i < n; i += 5) {
    const o = i * 3, l = 0.2126 * data[o] + 0.7152 * data[o + 1] + 0.0722 * data[o + 2];
    hist[Math.min(1023, l / 64 | 0)]++; tot++;
  }
  let a = 0, med = 0, p99 = 1023, gotMed = false;
  for (let i = 0; i < 1024; i++) { a += hist[i]; if (!gotMed && a >= tot * 0.5) { med = i; gotMed = true; } if (a >= tot * 0.99) { p99 = i; break; } }
  const cd = meta.color_data || {}, dl = cd.dng_levels || {};
  const bl = typeof dl.baseline_exposure === 'number' && dl.baseline_exposure > -50 ? dl.baseline_exposure : 0;
  const out = {
    w, h, data, half,
    medianLin: dec((med + 0.5) / 1024), p99Lin: dec((p99 + 0.5) / 1024), baseline: bl,
    meta: { make: meta.camera_make, model: meta.camera_model, iso: meta.iso_speed, flip: meta.flip, rawW: rw, rawH: rh, timestamp: meta.timestamp || 0 }   // timestamp: LibRaw's capture time as a time_t (the camera's clock run through mktime; 0 = none), read back by FL.rawStamp
  };
  try { lr.delete && lr.delete(); } catch (e) {}
  return out;
}
