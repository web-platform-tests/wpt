// Shared helpers for the Cross-Origin Storage (COS) host integration tests
// (fetch/, html/, css/, import-attribute/). Requires resources/helpers.js to
// already be loaded.
//
// https://wicg.github.io/cross-origin-storage/#storing-fetched-resources

// Absolute so that it resolves the same way from every directory and worker.
const COS_RESOURCE_URL =
  new URL('/cross-origin-storage/resources/cos-resource.py', self.location.href).href;

// Adds the `allow` query parameter that makes cos-resource.py send a
// `Cross-Origin-Storage-Allow-Origin` header. `allow` is a single header value
// or an array of origins, which are comma-separated as the header requires
// (https://wicg.github.io/cross-origin-storage/#allow-origin-header).
function cosAddAllow_(params, allow) {
  if (allow !== undefined) {
    params.set('allow', Array.isArray(allow) ? allow.join(', ') : allow);
  }
}

// A URL that serves exactly `content` as `type`, optionally with a
// `Cross-Origin-Storage-Allow-Origin` response header. The integrations read
// a list-form scope ceiling from the fetched resource's own response, so this
// is how a test authorizes listed origins for a host integration write. The
// URL is same-origin unless `origin` names another origin to serve it from.
function cosResourceUrl(content, type = 'text/plain', {allow, origin} = {}) {
  const params = new URLSearchParams({content, type});
  cosAddAllow_(params, allow);
  if (origin === undefined) {
    return `${COS_RESOURCE_URL}?${params}`;
  }
  // Served from `origin`, with CORS headers, so this document can fetch it in
  // CORS mode, as `integrity` requires of a cross-origin request.
  params.set('cors', '');
  const url = new URL(COS_RESOURCE_URL);
  url.search = params;
  return new URL(url.pathname + url.search, origin).href;
}

// Like `cosResourceUrl()`, but every request for the returned `url` is
// counted under `counter` on the server, and its response is not cacheable.
// Pass `counter` to `cosRequestCount()` to learn whether a load reached the
// network at all.
function cosCountedResourceUrl(content, type = 'text/plain', {allow} = {}) {
  const counter = crypto.randomUUID();
  const params = new URLSearchParams({content, type, counter});
  cosAddAllow_(params, allow);
  return {url: `${COS_RESOURCE_URL}?${params}`, counter};
}

// Resolves to the number of requests the server has counted under `counter`.
async function cosRequestCount(counter) {
  const response = await fetch(`${COS_RESOURCE_URL}?${new URLSearchParams({count: counter})}`,
                               {cache: 'no-store'});
  return Number(await response.text());
}

// A same-origin URL that serves a copy of Ahem with unique trailing bytes, so
// that its hash is one nothing has stored before. Fetch the URL to learn the
// bytes (see `cosIntegrityOfUrl()`).
function cosUniqueFontUrl(label, {allow} = {}) {
  const params = new URLSearchParams({kind: 'font', token: cosUniqueContent(label)});
  cosAddAllow_(params, allow);
  return `${COS_RESOURCE_URL}?${params}`;
}

// A same-origin URL that serves a copy of /css/support/60x60-green.png with
// unique trailing bytes, so that its hash is one nothing has stored before.
function cosUniqueImageUrl(label, {allow} = {}) {
  const params = new URLSearchParams({kind: 'image', token: cosUniqueContent(label)});
  cosAddAllow_(params, allow);
  return `${COS_RESOURCE_URL}?${params}`;
}

// Fetches `url` without COS and returns the Subresource Integrity string and
// the COS hash of its bytes.
async function cosIntegrityOfUrl(url) {
  const bytes = new Uint8Array(await (await fetch(url)).arrayBuffer());
  return {
    integrity: await cosSha256Integrity(bytes),
    hash: cosHash(await cosSha256Hex(bytes)),
    bytes,
  };
}

// A same-origin URL that reliably 404s, so that a load that succeeds against it
// can only have been served from COS. Resolved against this context's own
// location, which avoids a slow or hanging DNS lookup for an invented host.
function cosBrokenUrl(extension = 'txt') {
  return new URL(`./does-not-exist-${Math.random()}.${extension}`, self.location.href).href;
}

// Rejects with NotFoundError if `hash` is not readable by this origin. Used
// after a write that the spec says must not store anything: this origin would
// be a storing origin of any entry it wrote, so a stored entry would be read.
async function cosAssertNotStored(t, hash, description) {
  await promise_rejects_dom(t, 'NotFoundError',
    navigator.crossOriginStorage.getFileHandle(hash), description);
}

// Resolves true when `family` loaded through at least one @font-face. Both
// `document.fonts.check()` and an empty `document.fonts.load()` result report
// success for a face that failed or a `src` the parser dropped, so this checks
// each face's status.
async function cosFontLoaded(family) {
  let faces;
  try {
    faces = await document.fonts.load(`16px "${family}"`);
  } catch (e) {
    return false;
  }
  return faces.length > 0 && faces.every((face) => face.status === 'loaded');
}

// A per-run unique stylesheet that colors `#${id}` rgb(1, 2, 3).
function cosUniqueStylesheet(label, id) {
  return `#${id} { color: rgb(1, 2, 3); }\n/* ${cosUniqueContent(label)} */\n`;
}

// A per-run unique module whose default export is `value`.
function cosUniqueModule(label, value) {
  return `export default ${JSON.stringify(value)};\n// ${cosUniqueContent(label)}\n`;
}

// Registers resources/cos-fetch-sw.js under a fresh scope and resolves with a
// function that runs fetch(url, init) inside it. Window only.
async function cosServiceWorkerFetcher(t) {
  const base = '/cross-origin-storage/resources/';
  const scope = `${base}cos-fetch-sw-scope-${Math.random()}/`;
  const reg = await navigator.serviceWorker.register(`${base}cos-fetch-sw.js`, {scope});
  t.add_cleanup(() => reg.unregister());
  const sw = reg.installing || reg.waiting || reg.active;
  // Checked after the listener is attached, so an activation that lands in
  // between cannot be missed.
  await new Promise((resolve) => {
    const check = () => {
      if (sw.state === 'activated') resolve();
    };
    sw.addEventListener('statechange', check);
    check();
  });
  return (url, init) => new Promise((resolve) => {
    const channel = new MessageChannel();
    channel.port1.onmessage = ({data}) => resolve(data);
    reg.active.postMessage({port: channel.port2, url, init}, [channel.port2]);
  });
}

// Runs a COS-opted-in fetch() of `url` inside the RemoteContext `ctx` and
// reports a plain, serializable result, {ok: true, text} or {ok: false, name}.
// A refused lookup becomes an ordinary network failure, not a COS error. A
// relative `url` resolves against the remote page.
async function cosRemoteFetch(ctx, url, integrity, crossOriginStorage) {
  return ctx.execute_script(async (url, integrity, crossOriginStorage) => {
    try {
      const response = await fetch(url, {integrity, crossOriginStorage});
      return {ok: response.ok, text: await response.text(), name: null};
    } catch (e) {
      return {ok: false, text: null, name: e.name};
    }
  }, [url, integrity, crossOriginStorage]);
}

// A URL relative to a remote executor page that 404s there, so that a remote
// load of it that succeeds can only have been served from COS.
function cosRemoteBrokenUrl(extension = 'txt') {
  return `./does-not-exist-${Math.random()}.${extension}`;
}
