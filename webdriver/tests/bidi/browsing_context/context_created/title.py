import pytest
from webdriver.bidi.modules.script import ContextTarget

from .. import find_context_info

pytestmark = pytest.mark.asyncio

CONTEXT_CREATED_EVENT = "browsingContext.contextCreated"


@pytest.mark.parametrize("type_hint", ["tab", "window"])
async def test_initial_about_blank(
    bidi_session, subscribe_events, wait_for_event, wait_for_future_safe, type_hint
):
    # Subscribe first so replayed events for existing contexts are skipped.
    await subscribe_events([CONTEXT_CREATED_EVENT])
    # Register listener before create to capture the live event.
    on_created = wait_for_event(CONTEXT_CREATED_EVENT)

    # Exercise both tab and window creation paths.
    new_context = await bidi_session.browsing_context.create(type_hint=type_hint)
    try:
        # Bound the wait so a missing event fails cleanly instead of hanging.
        context_info = await wait_for_future_safe(on_created)

        # Confirm the event matches the newly created context.
        assert context_info["context"] == new_context["context"]
        # New context holds initial about:blank, which has no title.
        assert context_info["title"] == ""
    finally:
        # Remove the extra context even when an assertion fails.
        await bidi_session.browsing_context.close(context=new_context["context"])


async def test_window_open(
    bidi_session,
    top_context,
    inline,
    subscribe_events,
    wait_for_event,
    wait_for_future_safe,
):
    # Pass a titled URL so delayed post-navigation events fail.
    url = inline("<title>Opened</title>")

    # Subscribe first so replayed events for existing contexts are skipped.
    await subscribe_events([CONTEXT_CREATED_EVENT])
    # Register listener before window.open to capture the live event.
    on_created = wait_for_event(CONTEXT_CREATED_EVENT)

    # Script-opened windows are top-level traversables too.
    result = await bidi_session.script.evaluate(
        expression=f'window.open("{url}")',
        target=ContextTarget(top_context["context"]),
        await_promise=False,
    )
    try:
        # Bound the wait so a missing event fails cleanly.
        context_info = await wait_for_future_safe(on_created)

        # Confirm the event matches the window opened by script.
        assert context_info["context"] == result["value"]["context"]
        # Event fires on initial about:blank before navigation, so title is empty.
        assert context_info["title"] == ""
    finally:
        # Remove the opened window even when an assertion fails.
        await bidi_session.browsing_context.close(context=result["value"]["context"])


async def test_existing_context(
    bidi_session, new_tab, inline, subscribe_events, wait_for_event, wait_for_future_safe
):
    # Wait for load so the document title is active before subscribe replays.
    await bidi_session.browsing_context.navigate(
        context=new_tab["context"],
        url=inline("<title>Some title</title>"),
        wait="complete",
    )

    # Register listener before subscribe because replay fires during subscribe.
    on_created = wait_for_event(CONTEXT_CREATED_EVENT)
    # Scope subscribe to this tab so only its replay is received.
    await subscribe_events([CONTEXT_CREATED_EVENT], contexts=[new_tab["context"]])
    # Bound the wait so a missing replay fails cleanly.
    context_info = await wait_for_future_safe(on_created)

    # Confirm the replayed event is for the navigated tab.
    assert context_info["context"] == new_tab["context"]
    # Replayed event reports the active document's title.
    assert context_info["title"] == "Some title"


async def test_iframe(
    bidi_session,
    new_tab,
    inline,
    iframe,
    subscribe_events,
    wait_for_event,
    wait_for_future_safe,
):
    # Give the iframe a title it could leak if creation fires late.
    url = inline(f"<title>Top title</title>{iframe('<title>Iframe title</title>')}")
    # Subscribe to this tab first so its existing-context replay is skipped.
    await subscribe_events([CONTEXT_CREATED_EVENT], contexts=[new_tab["context"]])
    # Register listener before navigating so the iframe's creation event is captured.
    on_created = wait_for_event(CONTEXT_CREATED_EVENT)

    # Wait for load so the child navigable exists in the context tree.
    await bidi_session.browsing_context.navigate(
        context=new_tab["context"], url=url, wait="complete"
    )
    # Bound the wait so a missing iframe event fails cleanly.
    context_info = await wait_for_future_safe(on_created)

    # Fetch the tab tree to verify the event belongs to the created iframe.
    contexts = await bidi_session.browsing_context.get_tree(root=new_tab["context"])
    # Confirm the event matches the created iframe.
    assert context_info["context"] == contexts[0]["children"][0]["context"]
    # Child navigables omit the field.
    assert "title" not in context_info


@pytest.mark.parametrize("domain", ["", "alt"], ids=["same_origin", "cross_origin"])
async def test_existing_iframe(
    bidi_session,
    new_tab,
    inline,
    iframe,
    subscribe_events,
    wait_for_events,
    domain,
):
    # Serve both frames over the test host so domain="" is genuinely same-origin.
    url = inline(
        f"<title>Top title</title>{iframe('<title>Iframe title</title>', domain=domain)}"
    )
    # Wait for load so both documents' titles are active before subscribe replays.
    await bidi_session.browsing_context.navigate(
        context=new_tab["context"], url=url, wait="complete"
    )
    # Fetch the iframe's context ID so we can match its replayed event.
    contexts = await bidi_session.browsing_context.get_tree(root=new_tab["context"])
    iframe_id = contexts[0]["children"][0]["context"]

    # Collect multiple replayed events because subscribe emits parent and child.
    with wait_for_events([CONTEXT_CREATED_EVENT]) as waiter:
        # Scoped subscribe replays events for the tab and its iframe.
        await subscribe_events([CONTEXT_CREATED_EVENT], contexts=[new_tab["context"]])
        # Wait until both the tab and iframe replay events arrive.
        events = await waiter.get_events(lambda events: len(events) >= 2)

    # Scoped subscribe should emit only the tab and its single iframe.
    assert len(events) == 2
    # Waiter yields (method, data) pairs; extract the payload dicts.
    event_data = [data for _, data in events]

    # Look up parent payload by ID since replay order is not under test.
    top_info = find_context_info(event_data, new_tab["context"])
    # Fail cleanly if the top-level replay is missing.
    assert top_info is not None, "Missing event for top-level context"
    # Child title must not overwrite the top-level replay title.
    assert top_info["title"] == "Top title"

    # Look up iframe payload by ID to verify child omission.
    iframe_info = find_context_info(event_data, iframe_id)
    # Fail cleanly if the iframe replay is missing.
    assert iframe_info is not None, "Missing event for iframe context"
    # Child navigables omit the field.
    assert "title" not in iframe_info
