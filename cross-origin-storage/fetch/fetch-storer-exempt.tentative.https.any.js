// META: global=window,dedicatedworker
// META: script=../resources/helpers.js
// META: script=../resources/integration-helpers.js
//
// https://wicg.github.io/cross-origin-storage/#lookup-budget
// https://wicg.github.io/cross-origin-storage/#cross-site-probing
//
// Every site has a cross-site lookup budget, and a lookup through a host
// integration is charged on the same terms as a getFileHandle() call. Only a
// lookup answered by a sharing record written under the reader's own
// top-level site is uncharged ("is an uncharged lookup"), which includes the
// storing origin reading its own entry. That holds for any budget size, so
// the reads below must all succeed whatever the user agent's limit is.

'use strict';

// Enough repetitions that a per-lookup charge would run out of any plausible
// budget, all against a single entry this origin stored itself.
const REPEATS = 20;

promise_test(async t => {
  // The storing-origin exemption is a property of the lookup algorithm, not
  // of getFileHandle(), so it must hold for an integration lookup too.
  // If the fetch integration reached the registry by some other route it
  // would either be charged when it should not be, or -- worse -- not be
  // charged when it should.
  const content = cosUniqueContent('budget-fetch-storer-exempt');
  await cosStore(content);
  const integrity = await cosSha256Integrity(content);

  for (let i = 0; i < REPEATS; ++i) {
    const response = await fetch(cosBrokenUrl(), {integrity, crossOriginStorage: ''});
    assert_true(response.ok,
      `COS-served fetch ${i + 1} of ${REPEATS} of an entry this origin stored itself`);
    assert_equals(await response.text(), content);
  }
}, 'a storing origin is never charged for reading its own entry back through fetch()');
