import pytest
from webdriver.bidi.modules.script import ContextTarget

pytestmark = pytest.mark.asyncio

CONTEXT_DESTROYED_EVENT = "browsingContext.contextDestroyed"


async def test_top_level_context(
    bidi_session, new_tab, inline, subscribe_events, wait_for_event, wait_for_future_safe
):
    # Wait for load so the parsed title is active before closing.
    await bidi_session.browsing_context.navigate(
        context=new_tab["context"],
        url=inline("<title>Some title</title>"),
        wait="complete",
    )

    # Subscribe before closing so the destroy event is captured.
    await subscribe_events([CONTEXT_DESTROYED_EVENT])
    # Register listener before close so the event is not missed.
    on_destroyed = wait_for_event(CONTEXT_DESTROYED_EVENT)

    # Trigger contextDestroyed to verify title survives teardown.
    await bidi_session.browsing_context.close(context=new_tab["context"])
    # Bound the wait so a missing destroy event fails cleanly.
    context_info = await wait_for_future_safe(on_destroyed)

    # Confirm the event matches the closed context.
    assert context_info["context"] == new_tab["context"]
    # Closed top-level traversable reports its last title.
    assert context_info["title"] == "Some title"


async def test_initial_about_blank(
    bidi_session, new_tab, subscribe_events, wait_for_event, wait_for_future_safe
):
    # Subscribe before closing so the destroy event is captured.
    await subscribe_events([CONTEXT_DESTROYED_EVENT])
    # Register listener before close so the event is not missed.
    on_destroyed = wait_for_event(CONTEXT_DESTROYED_EVENT)

    # Close the tab while it still shows initial about:blank.
    await bidi_session.browsing_context.close(context=new_tab["context"])
    # Bound the wait so a missing destroy event fails cleanly.
    context_info = await wait_for_future_safe(on_destroyed)

    # Confirm the event matches the closed tab.
    assert context_info["context"] == new_tab["context"]
    # Initial about:blank has no title element, so title is empty.
    assert context_info["title"] == ""


@pytest.mark.parametrize("domain", ["", "alt"], ids=["same_origin", "cross_origin"])
async def test_iframe_only(
    bidi_session,
    new_tab,
    inline,
    iframe,
    subscribe_events,
    wait_for_event,
    wait_for_future_safe,
    domain,
):
    # Serve both frames over the test host so domain="" is genuinely same-origin.
    url = inline(
        f"<title>Top title</title>{iframe('<title>Iframe title</title>', domain=domain)}"
    )
    # Wait for load so the iframe's document and title are active before removal.
    await bidi_session.browsing_context.navigate(
        context=new_tab["context"], url=url, wait="complete"
    )
    # Fetch the iframe's context ID to match the upcoming destroy event.
    contexts = await bidi_session.browsing_context.get_tree(root=new_tab["context"])
    iframe_id = contexts[0]["children"][0]["context"]

    # Subscribe before removing the iframe so its destroy event is captured.
    await subscribe_events([CONTEXT_DESTROYED_EVENT])
    # Register listener before removal so the event is not missed.
    on_destroyed = wait_for_event(CONTEXT_DESTROYED_EVENT)

    # Removing the iframe destroys only its child navigable.
    await bidi_session.script.evaluate(
        expression="document.querySelector('iframe').remove()",
        target=ContextTarget(new_tab["context"]),
        await_promise=False,
    )
    # Bound the wait so a missing iframe destroy event fails cleanly.
    context_info = await wait_for_future_safe(on_destroyed)

    # Confirm the event matches the removed iframe.
    assert context_info["context"] == iframe_id
    # Child navigables omit the field.
    assert "title" not in context_info


@pytest.mark.parametrize("domain", ["", "alt"], ids=["same_origin", "cross_origin"])
async def test_top_level_context_with_iframe(
    bidi_session,
    new_tab,
    inline,
    iframe,
    subscribe_events,
    wait_for_event,
    wait_for_future_safe,
    domain,
):
    # Serve both frames over the test host so domain="" is genuinely same-origin.
    url = inline(
        f"<title>Top title</title>{iframe('<title>Iframe title</title>', domain=domain)}"
    )
    # Wait for load so both documents' titles are active before closing.
    await bidi_session.browsing_context.navigate(
        context=new_tab["context"], url=url, wait="complete"
    )
    # Fetch the iframe's context ID to verify the nested destroyed child.
    contexts = await bidi_session.browsing_context.get_tree(root=new_tab["context"])
    iframe_id = contexts[0]["children"][0]["context"]

    # Subscribe before closing so the destroy event is captured.
    await subscribe_events([CONTEXT_DESTROYED_EVENT])
    # Register listener before close so the event is not missed.
    on_destroyed = wait_for_event(CONTEXT_DESTROYED_EVENT)

    # Closing the tab reports its whole tree, iframe included.
    await bidi_session.browsing_context.close(context=new_tab["context"])
    # Bound the wait so a missing destroy event fails cleanly.
    context_info = await wait_for_future_safe(on_destroyed)

    # Confirm the event matches the closed tab.
    assert context_info["context"] == new_tab["context"]
    # Child title must not overwrite the top-level title.
    assert context_info["title"] == "Top title"
    # Confirm the nested child matches the created iframe.
    assert context_info["children"][0]["context"] == iframe_id
    # Nested child navigables omit the field too.
    assert "title" not in context_info["children"][0]
