import pytest
from webdriver.bidi.modules.script import ContextTarget

pytestmark = pytest.mark.asyncio

CONTEXT_DESTROYED_EVENT = "browsingContext.contextDestroyed"


@pytest.mark.parametrize("type_hint", ["tab", "window"])
async def test_top_level_context(
    bidi_session,
    inline,
    subscribe_events,
    wait_for_event,
    wait_for_future_safe,
    type_hint,
):
    # Exercise both tab and window teardown paths.
    new_context = await bidi_session.browsing_context.create(type_hint=type_hint)
    # Wait for load so the parsed title is active before closing.
    await bidi_session.browsing_context.navigate(
        context=new_context["context"],
        url=inline("<title>Some title</title>"),
        wait="complete",
    )

    # Subscribe before closing so the destroy event is captured.
    await subscribe_events([CONTEXT_DESTROYED_EVENT])
    # Register listener before close so the event is not missed.
    on_destroyed = wait_for_event(CONTEXT_DESTROYED_EVENT)

    # Trigger contextDestroyed to verify title survives teardown.
    await bidi_session.browsing_context.close(context=new_context["context"])
    # Bound the wait so a missing destroy event fails cleanly.
    context_info = await wait_for_future_safe(on_destroyed)

    # Confirm the event matches the closed context.
    assert context_info["context"] == new_context["context"]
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


async def test_after_modification(
    bidi_session, new_tab, inline, subscribe_events, wait_for_event, wait_for_future_safe
):
    # Establish a load-time title so stale caches fail after mutation.
    await bidi_session.browsing_context.navigate(
        context=new_tab["context"],
        url=inline("<title>Initial</title>"),
        wait="complete",
    )

    # Mutate the title post-load to catch load-time caching.
    await bidi_session.script.evaluate(
        expression="document.title = 'Updated'",
        target=ContextTarget(new_tab["context"]),
        await_promise=False,
    )

    # Subscribe before closing so the destroy event is captured.
    await subscribe_events([CONTEXT_DESTROYED_EVENT])
    # Register listener before close so the event is not missed.
    on_destroyed = wait_for_event(CONTEXT_DESTROYED_EVENT)

    # Trigger contextDestroyed to check the updated title survives teardown.
    await bidi_session.browsing_context.close(context=new_tab["context"])
    # Bound the wait so a missing destroy event fails cleanly.
    context_info = await wait_for_future_safe(on_destroyed)

    # Confirm the event matches the closed tab.
    assert context_info["context"] == new_tab["context"]
    # Report the latest title, not the load-time one.
    assert context_info["title"] == "Updated"


@pytest.mark.parametrize("domain", ["", "alt"], ids=["same_origin", "cross_origin"])
async def test_iframe(
    bidi_session,
    new_tab,
    inline,
    create_iframe,
    subscribe_events,
    wait_for_event,
    wait_for_future_safe,
    domain,
):
    # Leave opaque about:blank so domain="" is genuinely same-origin.
    await bidi_session.browsing_context.navigate(
        context=new_tab["context"],
        url=inline("<title>Top title</title>"),
        wait="complete",
    )
    # Give the iframe a title it could leak on destruction.
    iframe = await create_iframe(
        new_tab, inline("<title>Iframe title</title>", domain=domain)
    )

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
    assert context_info["context"] == iframe["context"]
    # Child navigables omit the field.
    assert "title" not in context_info


@pytest.mark.parametrize("domain", ["", "alt"], ids=["same_origin", "cross_origin"])
async def test_top_level_context_with_iframe(
    bidi_session,
    new_tab,
    inline,
    create_iframe,
    subscribe_events,
    wait_for_event,
    wait_for_future_safe,
    domain,
):
    # Leave opaque about:blank so domain="" is same-origin, and set a top title.
    await bidi_session.browsing_context.navigate(
        context=new_tab["context"],
        url=inline("<title>Top title</title>"),
        wait="complete",
    )
    # Give the iframe a distinct title it could leak into itself or the parent.
    iframe = await create_iframe(
        new_tab, inline("<title>Iframe title</title>", domain=domain)
    )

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
    assert context_info["children"][0]["context"] == iframe["context"]
    # Nested child navigables omit the field too.
    assert "title" not in context_info["children"][0]
