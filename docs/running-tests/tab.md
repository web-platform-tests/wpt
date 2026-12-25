# Tab.

[Tab.](https://gettab.dev) is a browser with its own engine, written in Rust.
Its `kingmaker` binary is also its WebDriver server: `wpt run` starts it with
`--webdriver=<port>`, which runs it headless and listens on 127.0.0.1 only.

Install Tab. from [gettab.dev](https://gettab.dev) (Linux x86-64 and macOS on
Apple Silicon). `wpt` looks for `kingmaker` on the `PATH`; pass `--binary` to
use another build:

    ./wpt run --binary /path/to/kingmaker tab [tests-to-run]

Tab. resolves host names through the operating system, so the WPT host names
must be in the hosts file, as described in
[Running Tests from the Local System](from-local-system). `wpt run` passes it
the WPT test CA (`tools/certs/cacert.pem`) with `--wpt-ca`.

The supported test types are testharness, reftest, crashtest and wdspec.
