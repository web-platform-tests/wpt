// META: title=Origin header of a form POST navigation from an HTTPS document to an HTTP URL
// META: script=/common/utils.js
// META: script=/common/get-host-info.sub.js
// META: timeout=long

// A form POST navigation from an HTTPS document to an HTTP URL is a
// downgrade. Per https://fetch.spec.whatwg.org/#append-a-request-origin-header,
// the `Origin` header is `null` if the request's referrer policy sends no
// referrer on a downgrade, as the default referrer policy
// (`strict-origin-when-cross-origin`) does.

const origins = get_host_info();
const stashPath = '/fetch/origin/resources/redirect-and-stash.py';

// Returns the `Origin` headers recorded by `redirect-and-stash.py` for `stash`,
// polling until the request has been received.
async function waitForRecordedOrigins(t, stash) {
  for (;;) {
    const response = await fetch(`${stashPath}?dump&stash=${stash}`);
    const recorded = await response.json();
    if (recorded !== null) {
      return recorded;
    }
    await new Promise(resolve => t.step_timeout(resolve, 100));
  }
}

// Opens an `about:blank` popup, which inherits this document's origin and
// policy container, sets its referrer policy with a `<meta name="referrer">`
// if `referrerPolicy` is given, and submits a POST form in it to an HTTP URL.
function testFormSubmissionDowngrade(referrerPolicy, expectedOrigin) {
  promise_test(
      async t => {
        const stash = token();
        const popup = window.open('about:blank');
        t.add_cleanup(() => popup.close());
        const doc = popup.document;
        if (referrerPolicy !== null) {
          const meta = doc.createElement('meta');
          meta.name = 'referrer';
          meta.content = referrerPolicy;
          doc.head.appendChild(meta);
        }
        const form = doc.body.appendChild(doc.createElement('form'));
        form.action = `${origins.HTTP_ORIGIN}${stashPath}?stash=${stash}`;
        form.method = 'POST';
        form.submit();

        const recordedOrigins = await waitForRecordedOrigins(t, stash);
        assert_equals(recordedOrigins[0], expectedOrigin);
      },
      `Origin header of a form POST navigation from HTTPS to HTTP with ${
          referrerPolicy === null ? 'the default referrer policy' :
                                    `referrer policy ${referrerPolicy}`}`);
}

// The document has no `Referrer-Policy` header, so the default referrer policy
// applies.
testFormSubmissionDowngrade(null, 'null');
testFormSubmissionDowngrade('strict-origin-when-cross-origin', 'null');
testFormSubmissionDowngrade('no-referrer-when-downgrade', 'null');
testFormSubmissionDowngrade('strict-origin', 'null');
testFormSubmissionDowngrade('origin', origins.HTTPS_ORIGIN);
testFormSubmissionDowngrade('unsafe-url', origins.HTTPS_ORIGIN);
