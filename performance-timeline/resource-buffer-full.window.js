// META: title=Resource Timing secondary buffer and droppedEntriesCount

for (const action of ['resize', 'clear', 'discard']) {
  promise_test(async t => {
    // Use a fresh global for each case because the count is cumulative.
    const frame = document.createElement('iframe');
    document.documentElement.append(frame);
    t.add_cleanup(() => frame.remove());
    const win = frame.contentWindow;
    const performance = win.performance;

    function nextDelivery(options) {
      return new Promise(resolve => {
        const observer = new win.PerformanceObserver((list, observer, info) => {
          observer.disconnect();
          resolve({
            names: list.getEntries().map(entry => entry.name),
            count: info?.droppedEntriesCount,
          });
        });
        observer.observe(options);
      });
    }

    async function load(url) {
      const delivery = nextDelivery({type: 'resource'});
      const response = await win.fetch(url);
      await response.arrayBuffer();
      return delivery;
    }

    const seed = new URL('resources/square.png?seed', location.href).href;
    const target = new URL('resources/square.png?target', location.href).href;
    performance.setResourceTimingBufferSize(1);
    const first = await load(seed);
    assert_array_equals(first.names, [seed]);

    const full = new Promise(resolve => {
      performance.addEventListener('resourcetimingbufferfull', () => {
        if (action === 'resize') {
          performance.setResourceTimingBufferSize(2);
        } else if (action === 'clear') {
          performance.clearResourceTimings();
        }
        resolve();
      }, {once: true});
    });
    const [live] = await Promise.all([load(target), full]);
    assert_array_equals(live.names, [target]);

    // Let the buffer-full task finish copying or discarding the entry.
    const mark = nextDelivery({type: 'mark'});
    performance.mark('after overflow');
    const control = await mark;

    const expected = action === 'resize' ? [seed, target] :
        action === 'clear' ? [target] : [seed];
    assert_array_equals(
        performance.getEntriesByType('resource').map(entry => entry.name),
        expected, 'Retained entries');
    const replay = await nextDelivery({type: 'resource', buffered: true});
    assert_array_equals(replay.names, expected, 'Buffered observer');
    assert_equals(first.count, 0, 'Direct insertion');
    assert_equals(live.count, 1, 'Secondary buffer admission');
    assert_equals(replay.count, 1, 'Count after the buffer-full task');
    assert_equals(control.count, 0, 'Mark observer');
  }, `A resource entering the secondary buffer counts once (${action})`);
}
