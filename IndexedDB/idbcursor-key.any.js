// META: global=window,worker
// META: title=IDBCursor.key
// META: script=resources/support.js

'use strict';

function cursor_key(key) {
  async_test(t => {
    let db;
    const open_rq = createdb(t);
    open_rq.onupgradeneeded = function(e) {
      db = e.target.result;
      const objStore = db.createObjectStore('test');
      objStore.add('data', key);
    };

    open_rq.onsuccess = t.step_func((e) => {
      const cursor_rq =
          db.transaction('test', 'readonly').objectStore('test').openCursor();

      let first = true;
      let firstCursor;
      cursor_rq.onsuccess = t.step_func((e) => {
        const cursor = e.target.result;

        if (first) {
          first = false;
          firstCursor = cursor;

          assert_equals(cursor.value, 'data', 'prerequisite cursor.value');

          assert_key_equals(cursor.key, key, 'key');
          assert_readonly(cursor, 'key');

          if (key instanceof Array) {
            cursor.key.push('new');
            key.push('new');

            assert_key_equals(cursor.key, key, 'key after array push');
          }

          cursor.continue();
        } else {
          assert_equals(cursor, null, 'cursor after finished');
          assert_equals(firstCursor.key, undefined, 'old cursor.key after cursor is finished');

          t.done();
        }
      });
    });
  });
}

cursor_key(1);
cursor_key('key');
cursor_key(['my', 'key']);
