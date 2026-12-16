# mypy: allow-untyped-defs

from .base import (WebDriverBrowser,  # noqa: F401
                   get_timeout_multiplier,  # noqa: F401
                   require_arg)
from ..executors import executor_kwargs as base_executor_kwargs
from ..executors.base import PytestExecutor  # noqa: F401
from ..executors.executorwebdriver import (WebDriverTestharnessExecutor,  # noqa: F401
                                           WebDriverRefTestExecutor,  # noqa: F401
                                           WebDriverCrashtestExecutor)  # noqa: F401

__wptrunner__ = {
    "product": "nordstjernen",
    "check_args": "check_args",
    "browser": "NordstjernenBrowser",
    "browser_kwargs": "browser_kwargs",
    "executor_kwargs": "executor_kwargs",
    "env_options": "env_options",
    "env_extras": "env_extras",
    "timeout_multiplier": "get_timeout_multiplier",
    "executor": {
        "testharness": "WebDriverTestharnessExecutor",
        "reftest": "WebDriverRefTestExecutor",
        "wdspec": "PytestExecutor",
        "crashtest": "WebDriverCrashtestExecutor",
    }
}


def check_args(**kwargs):
    require_arg(kwargs, "binary")


def browser_kwargs(logger, test_type, run_info_data, config, **kwargs):
    # Nordstjernen is its own WebDriver server (started with --webdriver),
    # so there is no separate driver binary by default.
    env = {}
    ca_cert_path = config.ssl_config["ca_cert_path"]
    if ca_cert_path:
        env["CURL_CA_BUNDLE"] = ca_cert_path
    return {"binary": kwargs["binary"],
            "webdriver_binary": kwargs.get("webdriver_binary") or kwargs["binary"],
            "webdriver_args": kwargs.get("webdriver_args"),
            "env": env}


def executor_kwargs(logger, test_type, test_environment, run_info_data,
                    **kwargs):
    rv = base_executor_kwargs(test_type, test_environment, run_info_data, **kwargs)
    rv["capabilities"] = {"browserName": "nordstjernen"}
    return rv


def env_options():
    return {}


def env_extras(**kwargs):
    return []


class NordstjernenBrowser(WebDriverBrowser):
    def __init__(self, logger, **kwargs):
        # Proxy auto-config is not supported, so a session asking for a PAC
        # proxy would be refused; run those tests without the proxy instead.
        super().__init__(logger, supports_pac=False, **kwargs)

    def restart_on_test_type_change(self, new_test_type, old_test_type):
        # wdspec tests use a different protocol class, so a restart is needed
        # when switching to or from them.
        wdspec_types = {"wdspec", "aamtest"}
        return old_test_type in wdspec_types or new_test_type in wdspec_types

    def make_command(self):
        return [self.webdriver_binary, "--webdriver=%d" % self.port] + self.webdriver_args
