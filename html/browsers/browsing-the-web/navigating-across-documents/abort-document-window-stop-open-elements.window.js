test(t => {
  const frame = document.body.appendChild(document.createElement("iframe"));
  t.add_cleanup(() => frame.remove());
  const doc = frame.contentDocument;
  doc.open();
  doc.write("<textarea>abc");
  const textarea = doc.querySelector("textarea");
  assert_equals(textarea.value, "abc", "value before window.stop()");
  textarea.value = "user";
  frame.contentWindow.stop();
  assert_true(textarea.isConnected, "textarea is still connected");
  assert_equals(textarea.value, "user", "value after window.stop()");
}, "window.stop() does not reset a textarea left open by the aborted parser");

test(t => {
  const frame = document.body.appendChild(document.createElement("iframe"));
  t.add_cleanup(() => frame.remove());
  const doc = frame.contentDocument;
  doc.open();
  doc.write("<style>p { color: red }");
  const style = doc.querySelector("style");
  assert_equals(style.sheet, null, "sheet before window.stop()");
  frame.contentWindow.stop();
  assert_true(style.isConnected, "style is still connected");
  assert_equals(style.sheet, null, "sheet after window.stop()");
}, "window.stop() does not update the style block of a style element left open by the aborted parser");
