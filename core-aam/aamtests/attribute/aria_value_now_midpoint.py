# Testing: https://w3c.github.io/aria/#document-handling_author-errors_states-properties

import pytest


pytestmark = [
    pytest.mark.parametrize("role", ["scrollbar", "separator", "slider"]),
    pytest.mark.parametrize(
        "valuenow", ["", 'aria-valuenow="invalid"'], ids=["missing", "invalid"]
    ),
]


@pytest.fixture
def page_url(inline, role, valuenow):
    controls = 'aria-controls="content"' if role == "scrollbar" else ""
    return inline(f"""
        <div id="test" role="{role}" tabindex="0" aria-label="Position"
             aria-valuemin="10" aria-valuemax="20" {controls} {valuenow}></div>
        <div id="content" style="height: 1em; overflow: auto">First line<br>Second line</div>
    """)


def test_atspi(atspi, session, page_url):
    session.url = page_url
    node = atspi.find_node("test", session.url)
    assert atspi.Value.get_current_value(node) == 15


def test_axapi(axapi, session, page_url):
    session.url = page_url
    node = axapi.find_node("test", session.url)
    error, value = axapi.AXUIElementCopyAttributeValue(node, "AXValue", None)
    assert error == 0
    assert value == 15


def test_uia(uia, session, page_url):
    session.url = page_url
    node = uia.find_node("test", session.url)
    assert node.GetCurrentPropertyValue(uia.PropertyId.RangeValueValue) == 15
