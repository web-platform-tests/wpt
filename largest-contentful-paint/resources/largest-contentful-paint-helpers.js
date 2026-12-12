// Shared helpers for the largest-contentful-paint tests: observing entries,
// checking their properties as individual subtests, and the image-upscaling
// test suite.

const image_delay = 2000;
const delay_pipe_value = image_delay / 1000;

// ---------------------------------------------------------------------------
// Entry filters
// ---------------------------------------------------------------------------

// Returns whether |entry| matches |filter|.
//
// |entry| is the LCP entry to check.
// |filter| is undefined (any entry), an object with 'url' and/or 'id', or a
// predicate function.
const matchesFilter = (entry, filter) => {
  if (filter === undefined)
    return true;
  if (typeof filter === 'function')
    return filter(entry);
  if ('url' in filter) {
    // Element Timing trims data: URLs to 100 characters to avoid storing
    // enormous inline images; Blink applies the same limit to LCP entries.
    // https://w3c.github.io/element-timing/#dom-performanceelementtiming-url
    const expectedUrl = new URL(filter.url, location.href).href;
    if (entry.url.substr(0, 100) !== expectedUrl.substr(0, 100))
      return false;
  }
  if ('id' in filter && entry.id !== filter.id)
    return false;
  return true;
};

// ---------------------------------------------------------------------------
// Observing entries
// ---------------------------------------------------------------------------

// Resolves with the entries matching |filter|, including buffered entries.
//
// |filter| selects which entries to consider (see matchesFilter()).
// |count| is the number of entries to wait for before settling (default 1).
// |settleMs| is the silence window after the last entry (default 0).
//
// Use withTimeout() to add a timeout.
const observeLCP = (filter, {count = 1, settleMs = 0} = {}) => {
  return new Promise(resolve => {
    const entries = [];
    let settle_id = null;
    const observer = new PerformanceObserver(entryList => {
      for (const entry of entryList.getEntries()) {
        if (!matchesFilter(entry, filter))
          continue;
        entries.push(entry);
        if (entries.length < count)
          continue;
        if (settle_id !== null)
          clearTimeout(settle_id);
        if (settleMs === 0) {
          observer.disconnect();
          resolve(entries);
          return;
        }
        settle_id = step_timeout(() => {
          observer.disconnect();
          resolve(entries);
        }, settleMs);
      }
    });
    observer.observe({type: 'largest-contentful-paint', buffered: true});
  });
};

// Awaits |entryPromise| in test |t| with a timeout.
//
// |t| is the current test; its step_timeout bounds the wait.
// |entryPromise| resolves with the awaited value.
// |message| is the rejection message used on timeout.
// |timeout| is the maximum wait in milliseconds (default 5000).
const withTimeout = async (t, entryPromise, message, timeout = 5000) => {
  let timeout_id;
  const timeoutPromise = new Promise((_, reject) => {
    timeout_id = t.step_timeout(
        () => reject(new DOMException(message, 'TimeoutError')), timeout);
  });
  try {
    return await Promise.race([entryPromise, timeoutPromise]);
  } finally {
    clearTimeout(timeout_id);
  }
};

// Registers a promise_test that fails if an LCP entry matching |filter| is
// observed.
//
// |filter| selects which entries to consider (see matchesFilter()).
// |duration| is the observation window in milliseconds (default 500).
// |name| is the subtest name.
const assertNoLCPEntry = (filter, {duration = 500, name} = {}) => {
  promise_test(async t => {
    const entries = [];
    const observer = new PerformanceObserver(entryList => {
      entries.push(...entryList.getEntries().filter(
          entry => matchesFilter(entry, filter)));
    });
    observer.observe({type: 'largest-contentful-paint', buffered: true});
    await new Promise(resolve => t.step_timeout(resolve, duration));
    observer.disconnect();
    assert_equals(entries.length, 0,
        'Should not have observed an LCP entry; observed: ' +
        entries.map(entry => entry.id || '(text)').join(', '));
  }, name || `No LCP entry within ${duration}ms`);
};

// Registers the invisible-images test: unrendered images must not be
// observable by LargestContentfulPaint.
const assertInvisibleImagesNotObservable = () => {
  assert_implements(window.LargestContentfulPaint,
                    "LargestContentfulPaint is not implemented");
  assertNoLCPEntry(entry => !!entry.url, {duration: 500,
      name: 'Images with opacity: 0, visibility: hidden, or display: none are not observable by LargestContentfulPaint.'});
};

// ---------------------------------------------------------------------------
// Checking entries
// ---------------------------------------------------------------------------

// Checks the PaintTimingMixin relationships of |entry|:
// https://w3c.github.io/paint-timing/#sec-performancepainttiming
// |timeLowerBound| is a lower bound on the time the entry was painted.
const checkPaintTiming = (entry, timeLowerBound) => {
  if (!('paintTime' in entry) || entry.paintTime === null) {
    // Implementations that do not expose paintTime cannot be checked for the
    // mixin relationships; renderTime is still expected to be after the bound.
    assert_greater_than_equal(entry.renderTime, timeLowerBound,
        'renderTime should be after the lower bound');
    return;
  }
  assert_greater_than_equal(entry.paintTime, timeLowerBound,
      'paintTime should represent the time when the UA started painting');
  if ('presentationTime' in entry && entry.presentationTime !== null) {
    assert_greater_than(entry.presentationTime, entry.paintTime);
    assert_equals(entry.presentationTime, entry.renderTime);
  } else {
    assert_equals(entry.renderTime, entry.paintTime);
  }
};

// Checks the properties of |entry|; a mismatch throws, failing the calling
// test.
//
// |expectedUrl| is the entry's url ('' for text entries).
// |expectedID| is the entry's id; unless 'skipElement' is passed, the entry's
//     element is checked against document.getElementById(expectedID).
// |expectedSize| is the entry's size, interpreted according to |options|; it
//     may be a function returning the (previously computed) value.
// |timeLowerBound| is a lower bound on the paint time of the entry, given as a
//     number or a function returning the (previously recorded) number.
//
// |options| may contain:
//   'text': the entry describes a text element (loadTime must be 0).
//   'sizeLowerBound': |expectedSize| is a lower bound on the size (inclusive).
//   'approximateSize': |expectedSize| is approximate.
//   'sizeRange': |expectedSize| is a [min, max] array (both inclusive), or a
//       lower bound (exclusive) when given as a scalar.
//   'skip': the size and timing checks are skipped.
//   'skipSize': the size is not checked.
//   'skipElement': the element is not checked (e.g. entries serialized via
//       toJSON() do not carry one).
//   'skipTiming': the time-related properties are not checked.
//   'skipLoadTime': the loadTime is not checked (e.g. CSS background images
//       can report 0).
//   'animated': the entry describes an animated image; renderTime must be
//       positive and smaller than the delay applied to the second frame.
const checkEntry = (entry, expectedUrl, expectedID, expectedSize,
                    timeLowerBound, options = []) => {
  const size = () => typeof expectedSize === 'function' ? expectedSize() : expectedSize;
  const lowerBound = () => typeof timeLowerBound === 'function' ? timeLowerBound() : timeLowerBound;

  assert_equals(entry.name, '', 'Entry name should be the empty string');
  assert_equals(entry.entryType, 'largest-contentful-paint',
      'Entry type should be largest-contentful-paint');
  assert_equals(entry.duration, 0, 'Entry duration should be 0');
  // The entry's url can be truncated.
  assert_equals(expectedUrl.substr(0, 100), entry.url.substr(0, 100),
      `Expected URL ${expectedUrl} should at least start with the entry's URL ${entry.url}`);
  assert_equals(entry.id, expectedID, 'Entry ID matches expected one');
  if (!options.includes('skipElement')) {
    assert_equals(entry.element, document.getElementById(expectedID),
        'Entry element is expected one');
  }

  if (!options.includes('skipSize') && !options.includes('skip')) {
    if (options.includes('sizeLowerBound')) {
      assert_greater_than_equal(entry.size, size());
    } else if (options.includes('approximateSize')) {
      assert_approx_equals(entry.size, size(), 1);
    } else if (options.includes('sizeRange')) {
      const bounds = size();
      if (Array.isArray(bounds)) {
        assert_greater_than_equal(entry.size, bounds[0],
            'Size should be within the expected range');
        assert_less_than_equal(entry.size, bounds[1],
            'Size should be within the expected range');
      } else {
        assert_greater_than(entry.size, bounds);
      }
    } else {
      assert_equals(entry.size, size());
    }
  }

  if (!options.includes('skipTiming') && !options.includes('skip')) {
    // Different coarsening of performance.now() and entry.renderTime may result in
    // rounding errors which cause performance.now() to be < renderTime.
    const epsilon = 0.00001;
    assert_greater_than_equal(performance.now() + epsilon, entry.renderTime,
        'renderTime should occur before the entry is dispatched to the observer.');
    assert_approx_equals(entry.startTime, entry.renderTime, 0.001,
        'startTime should be equal to renderTime to the precision of 1 millisecond.');
    checkPaintTiming(entry, lowerBound());
    if (options.includes('animated')) {
      assert_less_than(entry.renderTime, image_delay,
          'renderTime should be smaller than the delay applied to the second frame');
      assert_greater_than(entry.renderTime, 0,
          'renderTime should be larger than 0');
    } else if (options.includes('text')) {
      assert_equals(entry.loadTime, 0, 'Entry loadTime should be 0');
    } else if (!options.includes('skipLoadTime')) {
      assert_between_inclusive(entry.loadTime, lowerBound(), entry.renderTime,
          'loadTime should occur between the lower bound and the renderTime');
    }
  }
};

// Checks a LargestContentfulPaint |entry| of a text.
function checkTextEntry(entry, expectedID, expectedSize,
                        timeLowerBound, options = []) {
  checkEntry(entry, '', expectedID, expectedSize, timeLowerBound,
             options.concat(['text', 'sizeRange']));
}

// Checks a LargestContentfulPaint |entry| of an image element; delegates to
// checkEntry().
const checkImage = (entry, expectedUrl, expectedID, expectedSize, timeLowerBound, options = []) =>
    checkEntry(entry, expectedUrl, expectedID, expectedSize, timeLowerBound, options);

// Registers one promise_test per property of the first entry produced by
// |entriesPromise|. All subtests await the same entry, so a mismatch in one
// property is reported by its own subtest and does not prevent the remaining
// properties from being checked. |name| prefixes every subtest name; the other
// parameters and |options| are the same as checkEntry()'s.
const checkEntrySubtests = (entriesPromise, name, expectedUrl, expectedID,
                            expectedSize, timeLowerBound, options = []) => {
  const size = () => typeof expectedSize === 'function' ? expectedSize() : expectedSize;
  const lowerBound = () => typeof timeLowerBound === 'function' ? timeLowerBound() : timeLowerBound;
  const prefix = name.replace(/\.$/, '');
  const checks = [];
  const add = (description, check) => checks.push([description, check]);

  // Shared by every subtest: the timeout comes from the first subtest that
  // runs, so a missing entry makes the first subtest fail after |timeout| ms
  // and the remaining ones fail immediately instead of hanging.
  let entryWithTimeout = null;
  const getEntry = t => entryWithTimeout ||
      (entryWithTimeout = withTimeout(
          t, entriesPromise.then(entries => entries[0]),
          `No LCP entry observed for "${name}"`));

  add('name is the empty string', entry =>
    assert_equals(entry.name, '', 'Entry name should be the empty string'));
  add('entryType', entry =>
    assert_equals(entry.entryType, 'largest-contentful-paint',
      'Entry type should be largest-contentful-paint'));
  add('duration', entry =>
    assert_equals(entry.duration, 0, 'Entry duration should be 0'));
  add('url', entry =>
    assert_equals(expectedUrl.substr(0, 100), entry.url.substr(0, 100),
      `Expected URL ${expectedUrl} should at least start with the entry's URL ${entry.url}`));
  add('id', entry =>
    assert_equals(entry.id, expectedID, 'Entry ID matches expected one'));
  if (!options.includes('skipElement')) {
    add('element', entry =>
      assert_equals(entry.element, document.getElementById(expectedID),
        'Entry element is expected one'));
  }
  if (!options.includes('skipSize') && !options.includes('skip')) {
    add('size', entry => {
      if (options.includes('sizeLowerBound')) {
        assert_greater_than_equal(entry.size, size());
      } else if (options.includes('approximateSize')) {
        assert_approx_equals(entry.size, size(), 1);
      } else if (options.includes('sizeRange')) {
        const bounds = size();
        if (Array.isArray(bounds)) {
          assert_greater_than_equal(entry.size, bounds[0],
              'Size should be within the expected range');
          assert_less_than_equal(entry.size, bounds[1],
              'Size should be within the expected range');
        } else {
          assert_greater_than(entry.size, bounds);
        }
      } else {
        assert_equals(entry.size, size());
      }
    });
  }
  if (!options.includes('skipTiming') && !options.includes('skip')) {
    // Different coarsening of performance.now() and entry.renderTime may result
    // in rounding errors which cause performance.now() to be < renderTime.
    add('renderTime is not in the future', entry =>
      assert_greater_than_equal(performance.now() + 0.00001, entry.renderTime,
          'renderTime should occur before the entry is dispatched to the observer.'));
    add('startTime matches renderTime', entry =>
      assert_approx_equals(entry.startTime, entry.renderTime, 0.001,
          'startTime should be equal to renderTime to the precision of 1 millisecond.'));
    add('PaintTimingMixin', entry => checkPaintTiming(entry, lowerBound()));
    if (options.includes('animated')) {
      add('renderTime is before the second frame', entry =>
        assert_less_than(entry.renderTime, image_delay,
            'renderTime should be smaller than the delay applied to the second frame'));
      add('renderTime is positive', entry =>
        assert_greater_than(entry.renderTime, 0,
            'renderTime should be larger than 0'));
    } else if (options.includes('text')) {
      add('loadTime is 0', entry =>
        assert_equals(entry.loadTime, 0, 'Entry loadTime should be 0'));
    } else if (!options.includes('skipLoadTime')) {
      add('loadTime is within range', entry =>
        assert_between_inclusive(entry.loadTime, lowerBound(), entry.renderTime,
            'loadTime should occur between the lower bound and the renderTime'));
    }
  }

  for (const [description, check] of checks) {
    promise_test(async t => {
      check(await getEntry(t));
    }, `${prefix}: ${description}`);
  }
};

// ---------------------------------------------------------------------------
// Page helpers
// ---------------------------------------------------------------------------

// Creates an <img> for |src| with the given attributes, appends it to
// |container| and returns it.
const appendImage = (src, {id, width, height, style, container = document.body} = {}) => {
  const img = document.createElement('img');
  if (id !== undefined)
    img.id = id;
  img.src = src;
  if (width !== undefined)
    img.width = width;
  if (height !== undefined)
    img.height = height;
  if (style !== undefined)
    Object.assign(img.style, style);
  container.appendChild(img);
  return img;
};

const load_and_observe = url => {
  return new Promise(resolve => {
    (new PerformanceObserver(entryList => {
      for (let entry of entryList.getEntries()) {
        if (entry.url == url) {
          resolve(entryList.getEntries()[0]);
        }
      }
    })).observe({ type: 'largest-contentful-paint', buffered: true });
    const img = new Image();
    img.id = 'image_id';
    img.src = url;
    document.body.appendChild(img);
  });
};

const load_video_and_observe = url => {
  return new Promise(resolve => {
    (new PerformanceObserver(entryList => {
      for (let entry of entryList.getEntries()) {
        if (entry.url == url) {
          resolve(entryList.getEntries()[0]);
        }
      }
    })).observe({ type: 'largest-contentful-paint', buffered: true });
    const video = document.createElement("video");
    video.id = 'video_id';
    video.src = url;
    video.autoplay = true;
    video.muted = true;
    video.loop = true;
    document.body.appendChild(video);
  });
};

const raf = () => {
  return new Promise(resolve => requestAnimationFrame(resolve));
}

// ---------------------------------------------------------------------------
// Image upscaling tests
// ---------------------------------------------------------------------------

// Shared tests for image-upscaling.html and image-upscaling-empty-url.html:
// the two files differ only in how the popup hosting the image is opened, so
// all checks live here. Must be called after testharness.js, testdriver.js and
// /common/utils.js (for token()) are loaded. |openPopup| opens the popup
// window that hosts the tested image.
const run_image_upscaling_tests = openPopup => {
  const imageURL = `${window.location.origin}/images/blue.png`;

  async function load_image_and_get_lcp_size(t, imageStyle = {}, containerStyle = {}) {
    let popup;
    await test_driver.bless('Open a popup', () => {
      popup = openPopup();
      t.add_cleanup(() => popup.close());
    });

    // Ensure the popup document is ready before manipulating it.
    // Per spec, about:blank should load synchronously and should be
    // immediately ready. In older Gecko versions this may not be the case,
    // so we wait for pageshow if needed.
    if (popup.document.readyState !== 'complete') {
      await new Promise((resolve) =>
        popup.addEventListener('pageshow', resolve, { once: true })
      );
    }

    const image = popup.document.createElement('img');
    image.src = imageURL;

    // We decode the image to get the natural size (though it's a constant)
    await image.decode();
    const naturalWidth = image.width;
    const naturalHeight = image.height;
    const naturalSize = naturalWidth * naturalHeight;
    const container = popup.document.createElement('div');
    container.appendChild(image);

    const applyStyle = (el, style = {}) =>
      Object.entries(style).forEach(([k, v]) => el.style.setProperty(k, v));
    applyStyle(image, imageStyle);
    applyStyle(container, containerStyle);
    image.id = token();
    container.id = token();

    const entryReported = new Promise(resolve =>
      new popup.PerformanceObserver(entryList => {
        entryList.getEntries().forEach(entry => {
          if (entry.id === image.id || entry.id === container.id) {
            resolve(entry.size);
          }
        });
      }).observe({ type: 'largest-contentful-paint', buffered: true })
    );

    popup.document.body.appendChild(container);

    return {
      lcpSize: await entryReported,
      naturalSize,
      naturalWidth,
      naturalHeight
    };
  }

  /* We set the image to display: none when testing background,
  so that only the background is reported
  and not the image itself */
  const load_background_image_and_get_lcp_size = (t, style) =>
    load_image_and_get_lcp_size(t, { display: 'none' }, {
      position: 'absolute',
      'background-image': `url(${imageURL})`,
      ...style,
    });

  promise_test(async t => {
    const { naturalSize, lcpSize } = await load_image_and_get_lcp_size(t);
    assert_equals(lcpSize, naturalSize);
  }, 'Non-scaled image should report the natural size');

  promise_test(async t => {
    const { naturalSize, lcpSize } = await load_image_and_get_lcp_size(t,
      { width: '50px', height: '50px' });
    assert_equals(lcpSize, 50 * 50);
  }, 'A downscaled image (width/height) should report the displayed size');

  promise_test(async t => {
    const { naturalWidth, naturalHeight, lcpSize } = await load_image_and_get_lcp_size(t,
      { transform: 'scale(0.5)' });
    // The effective visual size rounds each dimension up to the nearest integer.
    assert_equals(lcpSize,
                  Math.ceil(naturalWidth * 0.5) * Math.ceil(naturalHeight * 0.5));
  }, 'A downscaled image (using scale) should report the displayed size');

  promise_test(async t => {
    const { naturalSize, lcpSize } = await load_image_and_get_lcp_size(t,
      { width: '500px', height: '500px' });
    assert_equals(lcpSize, naturalSize);
  }, 'An upscaled image (width/height) should report the natural size');

  promise_test(async t => {
    // Scale from the top left so the scaled image stays fully in the
    // viewport; otherwise the viewport intersection reduces the effective
    // visual size.
    const { naturalSize, lcpSize } = await load_image_and_get_lcp_size(t,
      {
        'transform-origin': 'top left',
        transform: 'scale(2.0)'
      });
    assert_equals(lcpSize, naturalSize);
  }, 'An upscaled image (using scale) should report the natural size');

  promise_test(async t => {
    const { naturalSize, lcpSize } = await load_image_and_get_lcp_size(t,
      { 'object-size': '300px 300px' });
    assert_equals(Math.floor(lcpSize), Math.floor(naturalSize));
  }, 'An upscaled image (using object-size) should report the natural size');

  promise_test(async t => {
    const { naturalSize, lcpSize } = await load_image_and_get_lcp_size(t,
      { 'object-position': '-100px 0' });
    assert_equals(lcpSize, 3498);
  }, 'Intersecting element with partial-intersecting image to report image intersection');

  promise_test(async t => {
    const { naturalSize, lcpSize } = await load_background_image_and_get_lcp_size(t,
      { width: '50px', height: '50px' });
    assert_equals(lcpSize, 50 * 50);
  }, 'A background image larger than the container should report the container size');

  promise_test(async t => {
    const { naturalSize, lcpSize } = await load_background_image_and_get_lcp_size(t,
      { width: '300px', height: '300px' });
    assert_equals(lcpSize, naturalSize);
  }, 'A background image smaller than the container should report the natural size');

  promise_test(async t => {
    const { naturalSize, lcpSize } = await load_background_image_and_get_lcp_size(t,
      {
        width: '300px',
        height: '300px',
        'background-size': '10px 10px',
        'background-repeat': 'no-repeat'
      });
    assert_equals(lcpSize, 100);
  }, 'A scaled-down background image should report the background size');
};
