// META: title=Web Storage in frames that inherit their origin
// META: script=/common/dispatcher/dispatcher.js
// META: script=/common/get-host-info.sub.js
// META: script=/common/utils.js
// META: script=/html/browsers/browsing-the-web/remote-context-helper/resources/remote-context-helper.js
// META: variant=?urlType=origin
// META: variant=?urlType=srcdoc
// META: variant=?urlType=blank

'use strict';

// A same-origin frame of the given type, in a new window. 'origin' loads a
// same-origin URL, while 'srcdoc' and 'blank' frames inherit the origin of
// their creator. The frame and the window share both local and session
// storage.
const urlType = new URL(location).searchParams.get('urlType');
let parent;
let frame;

promise_setup(async () => {
  parent = await new RemoteContextHelper().addWindow();
  frame = await (urlType === 'srcdoc' ? parent.addIframeSrcdoc() :
                                        parent.addIframe({urlType}));
  assert_equals(
      await frame.executeScript(() => self.origin),
      await parent.executeScript(() => self.origin),
      'the frame has the origin of its parent');
});

for (const storage of ['localStorage', 'sessionStorage']) {
  promise_test(async t => {
    const key = token();
    t.add_cleanup(() => parent.executeScript(
        (storage, key) => self[storage].removeItem(key), [storage, key]));

    await parent.executeScript(
        (storage, key) => self[storage].setItem(key, 'from parent'),
        [storage, key]);
    assert_equals(
        await frame.executeScript(
            (storage, key) => self[storage].getItem(key), [storage, key]),
        'from parent');
  }, `${storage} set by its parent can be read in a ${urlType} frame`);

  promise_test(async t => {
    const key = token();
    t.add_cleanup(() => parent.executeScript(
        (storage, key) => self[storage].removeItem(key), [storage, key]));

    await frame.executeScript(
        (storage, key) => self[storage].setItem(key, 'from frame'),
        [storage, key]);
    assert_equals(
        await parent.executeScript(
            (storage, key) => self[storage].getItem(key), [storage, key]),
        'from frame');
  }, `${storage} set in a ${urlType} frame can be read by its parent`);
}

// Starts listening for a storage event for `key` in `context`, and returns a
// function that waits for it and returns its key, newValue and url.
async function listenForStorageEvent(context, key) {
  await context.executeScript(key => {
    window.storageEvent = new Promise(resolve => {
      window.addEventListener('storage', function listener(event) {
        if (event.key === key) {
          window.removeEventListener('storage', listener);
          resolve({key: event.key, newValue: event.newValue, url: event.url});
        }
      });
    });
  }, [key]);
  return () => context.executeScript(() => window.storageEvent);
}

promise_test(async t => {
  const key = token();
  t.add_cleanup(() => parent.executeScript(
      key => localStorage.removeItem(key), [key]));
  const nextEvent = await listenForStorageEvent(parent, key);

  await frame.executeScript(
      key => localStorage.setItem(key, 'from frame'), [key]);
  assert_object_equals(await nextEvent(), {
    key,
    newValue: 'from frame',
    url: await frame.executeScript(() => location.href),
  });
}, `A change in a ${urlType} frame fires a storage event in its parent`);

promise_test(async t => {
  const key = token();
  t.add_cleanup(() => parent.executeScript(
      key => localStorage.removeItem(key), [key]));
  const nextEvent = await listenForStorageEvent(frame, key);

  await parent.executeScript(
      key => localStorage.setItem(key, 'from parent'), [key]);
  assert_object_equals(await nextEvent(), {
    key,
    newValue: 'from parent',
    url: await parent.executeScript(() => location.href),
  });
}, `A change in its parent fires a storage event in a ${urlType} frame`);
