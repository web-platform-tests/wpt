// Service worker used by transfer-write-gating.tentative.https.html. On
// message, it writes the given content through a transferred create-request
// handle and reports the outcome, including which step rejected, over the
// provided MessagePort. A service
// worker cannot enable the cross-origin-storage feature, so "verify and store"
// is expected to reject the close with NotAllowedError.
// https://wicg.github.io/cross-origin-storage/#verify-and-store

self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', (e) => e.waitUntil(self.clients.claim()));

self.addEventListener('message', async (e) => {
  const {port, handle, content} = e.data;
  let step = 'createWritable';
  try {
    const writable = await handle.createWritable();
    step = 'write';
    await writable.write(new Blob([content]));
    step = 'close';
    await writable.close();
    port.postMessage({ok: true});
  } catch (err) {
    port.postMessage({ok: false, step, name: err.name, message: err.message});
  }
});
