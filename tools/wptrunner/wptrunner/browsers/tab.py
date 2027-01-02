# mypy: allow-untyped-defs

"""Tab. (https://gettab.dev), a browser with its own engine written in Rust.

The `kingmaker` binary serves the W3C WebDriver protocol itself when it is
started with `--webdriver=<port>`; it then runs headless and listens on
127.0.0.1 only. `--wpt-ca` makes it trust the WPT test CA, the way other
products install that certificate into their test profile.

Tab. resolves host names through the system resolver, so the WPT hosts must be
in the hosts file (`./wpt make-hosts-file`).
"""

from .base import (WebDriverBrowser,  # noqa: F401
                   get_timeout_multiplier,  # noqa: F401
                   require_arg)
from ..executors import executor_kwargs as base_executor_kwargs
from ..executors.base import PytestExecutor  # noqa: F401
from ..executors.executorwebdriver import (WebDriverTestharnessExecutor,  # noqa: F401
                                           WebDriverRefTestExecutor,  # noqa: F401
                                           WebDriverCrashtestExecutor)  # noqa: F401

__wptrunner__ = {
    "product": "tab",
    "check_args": "check_args",
    "browser": "TabBrowser",
    "browser_kwargs": "browser_kwargs",
    "executor_kwargs": "executor_kwargs",
    "env_options": "env_options",
    "env_extras": "env_extras",
    "timeout_multiplier": "get_timeout_multiplier",
    "executor": {
        "testharness": "WebDriverTestharnessExecutor",
        "reftest": "WebDriverRefTestExecutor",
        "crashtest": "WebDriverCrashtestExecutor",
        "wdspec": "PytestExecutor",
    },
}


def check_args(**kwargs):
    require_arg(kwargs, "binary")


def browser_kwargs(logger, test_type, run_info_data, config, subsuite, **kwargs):
    return {
        "binary": kwargs["binary"],
        "binary_args": kwargs["binary_args"] + subsuite.config.get("binary_args", []),
        "server_config": config,
    }


def executor_kwargs(logger, test_type, test_environment, run_info_data, **kwargs):
    rv = base_executor_kwargs(test_type, test_environment, run_info_data, **kwargs)
    rv["capabilities"] = {}
    return rv


def env_extras(**kwargs):
    return []


def env_options():
    return {}


class TabBrowser(WebDriverBrowser):
    def __init__(self, logger, binary, server_config, binary_args=None, **kwargs):
        args = []
        ssl_config = server_config.ssl_config
        if ssl_config and ssl_config["ca_cert_path"]:
            args += ["--wpt-ca", ssl_config["ca_cert_path"]]
        if binary_args:
            args += binary_args
        super().__init__(logger, binary=binary, webdriver_binary=binary,
                         webdriver_args=args, **kwargs)

    def make_command(self):
        return [self.webdriver_binary, f"--webdriver={self.port}"] + self.webdriver_args
