// META: global=window,dedicatedworker
// META: script=resources/helpers.js
//
// Tests that "validate a COS request" accepts `http:` origins whose host is
// "localhost" or a subdomain of it:
// https://wicg.github.io/cross-origin-storage/#validate-a-cos-request
//
// This file is optional. An origin with such a host is potentially
// trustworthy only in a user agent that follows the name resolution rules in
// https://datatracker.ietf.org/doc/draft-ietf-dnsop-let-localhost-be-localhost/
// (see https://w3c.github.io/webappsec-secure-contexts/#is-origin-trustworthy).
// The loopback IP addresses, which every user agent treats as potentially
// trustworthy, are tested in getFileHandle-validation.tentative.https.any.js.

'use strict';

for (const origin of ['http://localhost', 'http://app.localhost']) {
  promise_test(async t => {
    const handle = await navigator.crossOriginStorage.getFileHandle(
      cosMissingHash(), {create: true, origins: [origin]});
    assert_true(handle instanceof FileSystemFileHandle);
  }, `getFileHandle({create:true}) accepts the loopback http: origin ${origin}`);
}
