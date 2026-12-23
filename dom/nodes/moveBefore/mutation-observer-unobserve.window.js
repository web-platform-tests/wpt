// META: title=moveBefore() and MutationObserver: unobserve()
"use strict";

test(() => {
  const root = document.createElement("div");
  const oldParent = root.appendChild(document.createElement("div"));
  const newParent = root.appendChild(document.createElement("div"));
  const target = oldParent.appendChild(document.createElement("div"));
  const observer = new MutationObserver(() => {});
  observer.observe(oldParent, { childList: true, subtree: true });

  // target remains observed through oldParent until mutation observers are notified.
  newParent.moveBefore(target, null);
  observer.unobserve(oldParent);
  target.append(document.createElement("span"));

  const records = observer.takeRecords();
  assert_equals(records.length, 1, "number of records");
  assert_equals(records[0].target, oldParent, "removal record target");
  assert_array_equals([...records[0].removedNodes], [target], "removal record removedNodes");
}, "unobserve() also stops observing a subtree moved out of the target by moveBefore()");
