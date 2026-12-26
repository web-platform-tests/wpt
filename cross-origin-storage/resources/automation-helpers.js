// Helpers for tests that drive the Cross-Origin Storage WebDriver extension
// commands (https://wicg.github.io/cross-origin-storage/#automation) through
// testdriver. Requires /resources/testdriver.js, testdriver-vendor.js, and
// resources/helpers.js to already be loaded, except that `cosSetup()` loads
// testdriver itself.
//
// Cross-Origin Storage state persists across test files: stored files, every
// site's cross-site lookup budget and write limit, and the user agent's
// limits. A file that depends on that state calls `cosAutomationSetup()`
// first, which starts it from a known state and restores the defaults once
// it ends, so that it neither depends on nor disturbs the files around it.

// Limits well above what any one test uses, for tests that only need the
// user agent's limits out of the way.
const COS_GENEROUS_LIMITS =
  {maxLookups: 1000, maxWrites: 1000, maxWriteBytes: 1e8, storageLimit: 1e8};

// Clears all Cross-Origin Storage state, turns GREASE'ing off, and applies
// `limits` (any of `maxLookups`, `maxWrites`, `maxWriteBytes`, `storageLimit`,
// and `maxOriginsListLength`), then registers a cleanup on `t` that
// clears the state again and restores the user agent's own limits. The
// cleanup is awaited before the next test starts, so call this at the start
// of every test that needs it.
async function cosAutomationSetup(t, limits = {}) {
  t.add_cleanup(() => test_driver.reset_cross_origin_storage());
  await test_driver.reset_cross_origin_storage();
  await test_driver.set_cross_origin_storage_limits({...limits, grease: false});
}

// Stores `content`, unique to the run, with `origins: '*'` and adds its hash
// to the Public Hash List, so that a global-scope read of it is disclosable
// without a widely deployed resource that earlier runs have also stored.
// Returns what cosStore() returns.
async function cosStoreOnPHL(content, options = {}) {
  const hash = cosHash(await cosSha256Hex(content));
  await test_driver.add_to_cross_origin_storage_public_hash_list([hash]);
  return cosStore(content, {...options, origins: '*'});
}

// The WebDriver commands of https://wicg.github.io/cross-origin-storage/#automation
// that a worker can ask its window to run (see `cosServeAutomation()`).
const COS_AUTOMATION_COMMANDS_ = [
  'reset_cross_origin_storage',
  'set_cross_origin_storage_limits',
  'add_to_cross_origin_storage_public_hash_list',
  'end_cross_origin_storage_windows',
];

// Workers cannot drive WebDriver. In a dedicated or shared worker, this
// installs a `test_driver` whose Cross-Origin Storage commands are forwarded
// to the window that created the worker, which runs them through its own
// testdriver once it has called `cosServeAutomation()` on the worker. That
// lets `cosAutomationSetup()` work unchanged in a worker. A worker whose window
// never calls `cosServeAutomation()` waits for it, so `.any.js` tests run in
// workers only through hand-written wrappers that do.
if (!self.document && !self.test_driver &&
    !(self.ServiceWorkerGlobalScope && self instanceof ServiceWorkerGlobalScope)) {
  const port = new Promise((resolve) => {
    const take = ({data}) => {
      if (data && data.type === 'cos-automation-port') {
        resolve(data.port);
      }
    };
    // A dedicated worker receives the port on its global, a shared worker on
    // the port its creator connected through.
    self.addEventListener('message', take);
    self.addEventListener('connect', ({ports: [connection]}) => {
      connection.addEventListener('message', take);
      connection.start();
    });
  });
  const pending = new Map();
  let nextId = 0;
  port.then((p) => {
    p.onmessage = ({data: {id, error}}) => {
      const {resolve, reject} = pending.get(id);
      pending.delete(id);
      if (error === undefined) {
        resolve();
      } else {
        reject(new Error(error));
      }
    };
  });
  self.test_driver = {};
  for (const command of COS_AUTOMATION_COMMANDS_) {
    self.test_driver[command] = async (...args) => {
      const p = await port;
      const id = nextId++;
      return new Promise((resolve, reject) => {
        pending.set(id, {resolve, reject});
        p.postMessage({id, command, args});
      });
    };
  }
}

// Window side of the worker `test_driver` above: runs the Cross-Origin Storage
// automation commands that `worker`, a Worker or SharedWorker, sends, and
// returns `worker`. Call it right after constructing the worker, for example
// `fetch_tests_from_worker(cosServeAutomation(new Worker(url)))`. The page
// loads testdriver.js and testdriver-vendor.js.
function cosServeAutomation(worker) {
  const {port1, port2} = new MessageChannel();
  port1.onmessage = async ({data: {id, command, args}}) => {
    let error;
    try {
      if (!COS_AUTOMATION_COMMANDS_.includes(command)) {
        throw new Error(`${command} is not a Cross-Origin Storage automation command`);
      }
      await test_driver[command](...args);
    } catch (e) {
      error = String(e);
    }
    port1.postMessage({id, error});
  };
  const target = self.SharedWorker && worker instanceof SharedWorker ? worker.port : worker;
  target.postMessage({type: 'cos-automation-port', port: port2}, [port2]);
  return worker;
}

let cosTestdriverLoaded_ = null;

// Runs `cosAutomationSetup()` with `limits` in a window, or in a worker whose
// window serves it with `cosServeAutomation()`. For `.any.js` tests, which
// cannot list testdriver.js in a `META: script` line, since it does not load
// in workers: in a window, this loads testdriver on first use.
async function cosSetup(t, limits = COS_GENEROUS_LIMITS) {
  if (self.document && !self.test_driver) {
    cosTestdriverLoaded_ ??= (async () => {
      for (const src of ['/resources/testdriver.js', '/resources/testdriver-vendor.js']) {
        await new Promise((resolve, reject) => {
          const script = document.createElement('script');
          script.src = src;
          script.onload = resolve;
          script.onerror = () => reject(new Error(`could not load ${src}`));
          document.head.append(script);
        });
      }
    })();
    await cosTestdriverLoaded_;
  }
  await cosAutomationSetup(t, limits);
}

// Gives this document a COS budget site of its own
// (https://wicg.github.io/cross-origin-storage/#budget-site). A test document
// is opened by script, so its budget site is the one its opener passed along,
// possibly null, which refuses every charged lookup and would let a check that
// a charged read is refused pass for the wrong reason. Activation notification
// sets the budget site to this document's own site. The transient activation
// then has to expire, so that pages this document opens are not brought up
// through user activation. Call it from `promise_setup()`. It leaves this
// document with sticky activation. A "*" write made here then clears the user
// activation gate at once, so the user activation gate tests cannot use it.
async function cosGiveDocumentBudgetSite() {
  await test_driver.bless('give this document a lookup budget of its own');
  for (let waited = 0; navigator.userActivation.isActive; waited += 100) {
    assert_less_than(waited, 30000, 'transient activation expires');
    await new Promise((resolve) => step_timeout(resolve, 100));
  }
}
