test(t => {
  const frame = document.body.appendChild(document.createElement("iframe"));
  t.add_cleanup(() => frame.remove());
  const doc = frame.contentDocument;
  doc.open();
  doc.write("<textarea>abc");
  const textarea = doc.querySelector("textarea");
  assert_equals(textarea.value, "abc", "value before document.open()");
  textarea.value = "user";
  doc.open();
  assert_false(textarea.isConnected, "textarea was removed");
  assert_equals(textarea.value, "user", "value after document.open()");
  doc.close();
}, "document.open() does not reset a textarea left open by a previous script-created parser");

promise_test(async t => {
  const frame = document.body.appendChild(document.createElement("iframe"));
  t.add_cleanup(() => frame.remove());
  frame.src = "resources/open-textarea-frame.html?pipe=trickle(1144:d10)";
  await t.step_wait(() => frame.contentDocument?.getElementById("textarea")?.value === "abc",
                    "textarea parsed", 5000, 20);
  const doc = frame.contentDocument;
  assert_equals(doc.readyState, "loading", "the network parser is still active");
  const textarea = doc.getElementById("textarea");
  textarea.value = "user";
  doc.open();
  assert_false(textarea.isConnected, "textarea was removed");
  assert_equals(textarea.value, "user", "value after document.open()");
  doc.close();
}, "document.open() does not reset a textarea left open by an active network parser");

test(t => {
  const frame = document.body.appendChild(document.createElement("iframe"));
  t.add_cleanup(() => frame.remove());
  assert_implements("HTMLSelectedContentElement" in frame.contentWindow, "selectedcontent");
  const doc = frame.contentDocument;
  doc.open();
  doc.write("<select><button><selectedcontent></selectedcontent></button>" +
            "<option>a</option><option selected>b");
  const selectedcontent = doc.querySelector("selectedcontent");
  doc.open();
  assert_false(selectedcontent.isConnected, "selectedcontent was removed");
  assert_equals(selectedcontent.innerHTML, "", "selectedcontent after document.open()");
  doc.close();
}, "document.open() does not update selectedcontent for an option left open by a previous script-created parser");

test(t => {
  const frame = document.body.appendChild(document.createElement("iframe"));
  t.add_cleanup(() => frame.remove());
  const doc = frame.contentDocument;
  doc.open();
  doc.write('<video><track kind="subtitles" default src="data:text/vtt,WEBVTT">');
  const track = doc.querySelector("video").textTracks[0];
  assert_equals(track.mode, "disabled", "mode before document.open()");
  doc.open();
  assert_equals(track.mode, "disabled", "mode after document.open()");
  doc.close();
}, "document.open() does not run automatic text track selection for a video left open by a previous script-created parser");
