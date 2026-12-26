// We have to set the url here to ensure we get the same escaping as in the harness
// and also to handle the case where the test changes the fragment
window.__wptrunner_url = arguments[0];
// Wrap the WebDriver callback, which can be a built-in function, so that tests
// which enumerate the window's native functions don't pick it up.
const resolve = arguments[arguments.length - 1];
window.__wptrunner_testdriver_callback = result => resolve(result);
window.__wptrunner_process_next_event();
