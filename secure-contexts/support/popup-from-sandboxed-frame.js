// Without allow-popups-to-escape-sandbox, the popup's initial about:blank gets a new opaque origin
// that the frame can't access.
const sandbox = "allow-scripts allow-popups allow-popups-to-escape-sandbox";
const secure = location.protocol === "https:";
const opener = https_dir + "support/open-popup-from-opaque-origin.html";
const opener_source = `<script>
const popup = window.open();
parent.postMessage(popup.isSecureContext, "*");
popup.close();
<\/script>`;

function popup_test(source, expected, name) {
  promise_test(async t => {
    const iframe = document.createElement("iframe");
    iframe.sandbox = sandbox;
    source(iframe);
    const message = new Promise(resolve => addEventListener("message", e => {
      if (e.source === iframe.contentWindow)
        resolve(e.data);
    }));
    document.body.append(iframe);
    t.add_cleanup(() => iframe.remove());

    assert_equals(await message, expected);
  }, name);
}

// The popup shares the frame's opaque origin. Whether it is a secure context depends on the origin
// that opaque origin was created from: for the srcdoc and data: frames, that is this page's.
popup_test(iframe => iframe.src = opener, true, "an https: frame");
popup_test(iframe => iframe.srcdoc = opener_source, secure, "a srcdoc frame");
popup_test(iframe => iframe.src = "data:text/html," + encodeURIComponent(opener_source), secure, "a data: frame");
popup_test(iframe => iframe.src = opener + "?navigate", true, "an https: frame whose popup is navigated to about:blank");
