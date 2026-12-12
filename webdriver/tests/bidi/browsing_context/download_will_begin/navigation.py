import random

import pytest
from webdriver.bidi.modules.script import ContextTarget

pytestmark = pytest.mark.asyncio

DOWNLOAD_WILL_BEGIN = "browsingContext.downloadWillBegin"
NAVIGATION_FAILED = "browsingContext.navigationFailed"
NAVIGATION_STARTED = "browsingContext.navigationStarted"


@pytest.fixture
def download_url(url):
    filename = f"navigation_filename{random.random()}.txt"
    return url(
        "/webdriver/tests/support/http_handlers/headers.py?"
        + f"header=Content-Disposition:attachment;%20filename={filename}"
    )


async def test_link_click_does_not_fail_navigation(
    bidi_session,
    subscribe_events,
    new_tab,
    inline,
    wait_for_event,
    wait_for_future_safe,
    download_url,
    expect_download_end,
):
    page_url = inline(f"""<a id="download_link" href="{download_url}">download</a>""")
    await bidi_session.browsing_context.navigate(
        context=new_tab["context"], url=page_url, wait="complete"
    )

    await subscribe_events(
        events=[DOWNLOAD_WILL_BEGIN, NAVIGATION_FAILED, NAVIGATION_STARTED],
        contexts=[new_tab["context"]],
    )

    # Per HTML "handle as a download", a navigation that becomes a download
    # ends without failing.
    events = []

    async def on_event(method, data):
        events.append(method)

    remove_listener = bidi_session.add_event_listener(NAVIGATION_FAILED, on_event)

    on_navigation_started = wait_for_event(NAVIGATION_STARTED)
    on_download_will_begin = wait_for_event(DOWNLOAD_WILL_BEGIN)

    # Expect one downloadEnd event for this test.
    expect_download_end(1)

    await bidi_session.script.evaluate(
        expression="download_link.click()",
        target=ContextTarget(new_tab["context"]),
        await_promise=True,
        user_activation=True,
    )

    navigation_event = await wait_for_future_safe(on_navigation_started)
    download_event = await wait_for_future_safe(on_download_will_begin)
    assert download_event["navigation"] == navigation_event["navigation"]

    assert events == []

    remove_listener()


@pytest.mark.parametrize("wait", ["none", "interactive", "complete"])
async def test_navigate(
    bidi_session,
    subscribe_events,
    new_tab,
    wait_for_event,
    wait_for_future_safe,
    download_url,
    expect_download_end,
    wait,
):
    await subscribe_events(
        events=[DOWNLOAD_WILL_BEGIN, NAVIGATION_FAILED],
        contexts=[new_tab["context"]],
    )

    events = []

    async def on_event(method, data):
        events.append(method)

    remove_listener = bidi_session.add_event_listener(NAVIGATION_FAILED, on_event)

    on_download_will_begin = wait_for_event(DOWNLOAD_WILL_BEGIN)

    # Expect one downloadEnd event for this test.
    expect_download_end(1)

    # The navigation ends when the download starts.
    result = await bidi_session.browsing_context.navigate(
        context=new_tab["context"], url=download_url, wait=wait
    )

    download_event = await wait_for_future_safe(on_download_will_begin)
    assert result == {
        "navigation": download_event["navigation"],
        "url": download_url,
    }

    assert events == []

    remove_listener()
