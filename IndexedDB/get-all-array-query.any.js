// META: global=window,worker
// META: title=IndexedDB: Read an array query key only once
// META: script=resources/support.js
'use strict';

for (const source of ['IDBObjectStore', 'IDBIndex']) {
  for (const method of ['getAll', 'getAllKeys']) {
    indexeddb_test(
        (t, db) => {
          const store = db.createObjectStore('store');
          store.createIndex('index', 'tag');
          store.put({tag: [1]}, [1]);
          store.put({tag: [2]}, [2]);
        },
        (t, db) => {
          const store = db.transaction('store').objectStore('store');
          const target = source === 'IDBIndex' ? store.index('index') : store;
          let reads = 0;
          const query = [];
          Object.defineProperty(query, '0', {get: () => ++reads});
          const request = target[method](query);
          request.onsuccess = t.step_func_done(() => {
            assert_equals(reads, 1, 'Number of getter calls');
            assert_equals(request.result.length, 1);
            const result = request.result[0];
            assert_array_equals(method === 'getAll' ? result.tag : result, [1]);
          });
        },
        `${source}.${method}() reads the query array element once`);
  }
}
