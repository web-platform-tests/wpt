// META: script=/fetch/orb/resources/utils.js

const url =
  "http://{{domains[www1]}}:{{ports[http][0]}}/fetch/orb/resources/image.png";

expected_allow_fetch(
  url,
  (orb_test, message) =>
    promise_test(
      t => orb_test(t, header("Content-Range", "bytes 0-99/1010"), "slice(null,100)", "status(206)"),
      message("ORB shouldn't block opaque range of image/png starting at zero")),
  { headers: new Headers([["Range", "bytes=0-99"]]) });

expected_block_fetch(
  url,
  (orb_test, message) =>
    promise_test(
      t => orb_test(t, header("Content-Range", "bytes 10-99/1010"), "slice(10,100)", "status(206)"),
      message("ORB should block opaque range of image/png not starting at zero, that isn't subsequent")),
  { headers: new Headers([["Range", "bytes 10-99"]]) });

// The rest use the whole image, so it sniffs as image/png and the
// Content-Range check alone decides. A blocked fetch() response is
// indistinguishable from an allowed one, so these use <img>.
const imageOnly = { skip: ["fetch", "audio", "video", "script"] };

for (const [value, description] of [
  ["BYTES 0-1009/1010", "an uppercase unit"],
  ["bytes%09 0 - 1009%09/ 1010", "tabs and spaces around the numbers"],
  ["bytes 0-1009/*", "an unknown complete length"],
]) {
  expected_allow(
    url,
    (orb_test, message) =>
      promise_test(
        t => orb_test(t, header("Content-Range", value), "status(206)"),
        message(`ORB shouldn't block opaque range of image/png starting at zero with ${description}`)),
    imageOnly);
}

expected_block(
  url,
  (orb_test, message) =>
    promise_test(
      t => orb_test(t, header("Content-Range", "bytes 10-1009/*"), "status(206)"),
      message("ORB should block opaque range of image/png not starting at zero, with an unknown complete length")),
  imageOnly);
