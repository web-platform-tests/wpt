// Helpers for tests that drive the Cross-Origin Storage WebDriver extension
// commands (https://wicg.github.io/cross-origin-storage/#automation) through
// testdriver. Requires /resources/testdriver.js, testdriver-vendor.js, and
// resources/helpers.js to already be loaded.
//
// Cross-Origin Storage state persists across test files: stored files, every
// site's cross-site lookup budget and write limit, and the user agent's
// limits. A file that depends on that state calls `cosAutomationSetup()`
// first, which starts it from a known state and restores the defaults once
// it ends, so that it neither depends on nor disturbs the files around it.

// Clears all Cross-Origin Storage state, turns GREASE'ing off, and applies
// `limits` (`maxLookups`, `maxWrites`), then registers a cleanup on `t` that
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
