/* module worker: decodes one RAW per message. The page terminates it afterwards so the WASM heap is released. */
import { decodeRaw } from './decode.js';
self.onmessage = async e => {
  const { id, buf, opt } = e.data;
  try {
    const r = await decodeRaw(buf, opt, s => self.postMessage({ id, stage: s }));
    self.postMessage({ id, ok: r }, [r.data.buffer]);
  } catch (err) { self.postMessage({ id, err: String((err && err.message) || err) }); }
};
self.postMessage({ ready: true });
