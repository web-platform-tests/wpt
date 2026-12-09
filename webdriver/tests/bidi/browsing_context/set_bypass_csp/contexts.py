import pytest

from . import csp_page_url, is_csp_bypassed

pytestmark = pytest.mark.asyncio


async def test_contexts(bidi_session, new_tab, new_window, url):
    await bidi_session.browsing_context.set_bypass_csp(
        bypass=True, contexts=[new_tab["context"]]
    )

    assert await is_csp_bypassed(bidi_session, new_tab, csp_page_url(url)) is True
    assert await is_csp_bypassed(bidi_session, new_window, csp_page_url(url)) is False


async def test_multiple_contexts(bidi_session, new_tab, new_window, url):
    await bidi_session.browsing_context.set_bypass_csp(
        bypass=True, contexts=[new_tab["context"], new_window["context"]]
    )

    assert await is_csp_bypassed(bidi_session, new_tab, csp_page_url(url)) is True
    assert await is_csp_bypassed(bidi_session, new_window, csp_page_url(url)) is True


async def test_reset_with_null(bidi_session, new_tab, url):
    await bidi_session.browsing_context.set_bypass_csp(
        bypass=True, contexts=[new_tab["context"]]
    )
    assert await is_csp_bypassed(bidi_session, new_tab, csp_page_url(url)) is True

    await bidi_session.browsing_context.set_bypass_csp(
        bypass=None, contexts=[new_tab["context"]]
    )
    assert await is_csp_bypassed(bidi_session, new_tab, csp_page_url(url)) is False
