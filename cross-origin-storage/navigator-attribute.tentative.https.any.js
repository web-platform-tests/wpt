// META: global=window,dedicatedworker
//
// `navigator.crossOriginStorage` is a [SameObject] attribute that returns the
// global's CrossOriginStorageManager:
// https://wicg.github.io/cross-origin-storage/#the-crossoriginstoragemanager-interface

'use strict';

test(() => {
  assert_true(navigator.crossOriginStorage instanceof CrossOriginStorageManager,
    'the attribute returns a CrossOriginStorageManager');
  assert_equals(navigator.crossOriginStorage, navigator.crossOriginStorage,
    'every access returns the same object');
}, 'navigator.crossOriginStorage returns the same CrossOriginStorageManager on every access');
