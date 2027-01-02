# mypy: allow-untyped-defs, allow-untyped-calls

import logging
import sys
from os.path import join, dirname

from wptserve.config import ConfigBuilder
from wptrunner import environment, products, testloader, wptcommandline

wpt_root = join(dirname(__file__), "..", "..", "..", "..")
certs_dir = join(wpt_root, "tools", "certs")

test_paths = {"/": wptcommandline.TestRoot(wpt_root, wpt_root)}
environment.do_delayed_imports(None, test_paths)

logger = logging.getLogger()


def make_browser(env_config, binary_args):
    product_data = products.Product.from_product_name("tab")
    subsuite = testloader.Subsuite("", config={"binary_args": ["--bar"]})
    browser_kwargs = product_data.get_browser_kwargs(logger,
                                                     "testharness",
                                                     {"os": sys.platform},
                                                     config=env_config,
                                                     subsuite=subsuite,
                                                     binary="/usr/bin/kingmaker",
                                                     binary_args=binary_args)
    browser_cls = product_data.get_browser_cls("testharness")
    return browser_cls(logger, manager_number=0, port=4444, **browser_kwargs)


def test_tab_command_trusts_the_wpt_ca():
    ssl = {"type": "pregenerated",
           "pregenerated": {"host_key_path": join(certs_dir, "web-platform.test.key"),
                            "host_cert_path": join(certs_dir, "web-platform.test.pem"),
                            "ca_cert_path": join(certs_dir, "cacert.pem")}}
    with ConfigBuilder(logger, ssl=ssl) as env_config:
        browser = make_browser(env_config, ["--foo"])

    assert browser.make_command() == ["/usr/bin/kingmaker", "--webdriver=4444",
                                      "--wpt-ca", join(certs_dir, "cacert.pem"),
                                      "--foo", "--bar"]
    assert browser.url == "http://127.0.0.1:4444/"


def test_tab_command_without_ssl():
    with ConfigBuilder(logger) as env_config:
        browser = make_browser(env_config, [])

    assert browser.make_command() == ["/usr/bin/kingmaker", "--webdriver=4444", "--bar"]
