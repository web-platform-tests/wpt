// Helpers for the focusreset event tests.
// https://html.spec.whatwg.org/multipage/infrastructure.html#node-remove-focus-fixup
// https://html.spec.whatwg.org/multipage/webappapis.html#focus-fixup-rule

// focusreset is fired during "update the rendering", right after the focus
// fixup rule.

// Resolves in a new task.
function nextTask(t) {
  return new Promise(resolve => t.step_timeout(resolve, 0));
}

// Resolves after the next "update the rendering" has fully completed.
function afterNextRenderingUpdate() {
  return new Promise(resolve => {
    requestAnimationFrame(() => requestAnimationFrame(() => resolve()));
  });
}

// Resolves after the next "update the rendering" and an additional task, to
// give a chance for anything that was incorrectly deferred to run.
async function afterNextRenderingUpdateAndTask(t) {
  await afterNextRenderingUpdate();
  await nextTask(t);
}

// Makes sure the test isn't running from inside a rendering update (e.g. a
// ResizeObserver callback) and that the document is being rendered. Also
// asserts that the document has focus, since focusreset is only fired at
// documents that have focus.
function settle(t) {
  return new Promise(resolve => {
    requestAnimationFrame(() => t.step_timeout(resolve, 0));
  }).then(() => {
    assert_true(document.hasFocus(),
                'precondition: the test window has system focus');
  });
}

// Records focusreset events dispatched at or bubbling to |target| for the
// duration of the test |t|. Returns the array that the events are pushed into.
function recordFocusResets(t, target = document) {
  const events = [];
  const listener = e => events.push(e);
  target.addEventListener('focusreset', listener);
  t.add_cleanup(() => target.removeEventListener('focusreset', listener));
  return events;
}

// Records events of the given types dispatched at |target| (capturing, so that
// non-bubbling events on descendants are seen as well).
function recordEvents(t, target, types) {
  const events = [];
  const listener = e => events.push(e.type);
  for (const type of types) {
    target.addEventListener(type, listener, true);
  }
  t.add_cleanup(() => {
    for (const type of types) {
      target.removeEventListener(type, listener, true);
    }
  });
  return events;
}

// Creates an element that is removed when the test |t| finishes.
function createFocusable(t, tagName = 'button', parent = document.body) {
  const el = document.createElement(tagName);
  el.textContent = tagName;
  parent.append(el);
  t.add_cleanup(() => el.remove());
  return el;
}

// Removes |iframe| when the test |t| finishes, without leaving the window
// unfocused for the next test: some browsers stop treating the window as
// focused when a focused iframe is removed.
function removeIframeOnCleanup(t, iframe) {
  t.add_cleanup(() => {
    if (document.activeElement === iframe) {
      iframe.blur();
    }
    iframe.remove();
    if (!document.hasFocus()) {
      window.focus();
    }
  });
}
