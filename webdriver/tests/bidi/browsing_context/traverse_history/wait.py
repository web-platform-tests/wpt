# META: timeout=long

import asyncio

import pytest
import webdriver.bidi.error as error
from webdriver.bidi.modules.script import ContextTarget

pytestmark = pytest.mark.asyncio

USER_PROMPT_OPENED_EVENT = "browsingContext.userPromptOpened"

# Ask the browser not to put the page in the back/forward cache, so that going
# back to it loads it again.
NO_STORE = {"pipe": "header(Cache-Control,no-store)"}


async def evaluate(bidi_session, context, expression):
    result = await bidi_session.script.evaluate(
        expression=expression,
        target=ContextTarget(context),
        await_promise=False,
    )
    return result["value"]


async def navigate_pages(bidi_session, context, pages):
    for page in pages:
        await bidi_session.browsing_context.navigate(
            context=context, url=page, wait="complete"
        )


@pytest.mark.parametrize("wait", [None, "none", "interactive", "complete"])
async def test_returns_after_traversal(bidi_session, current_url, new_tab, inline, wait):
    pages = [inline("<div>page 1</div>"), inline("<div>page 2</div>")]
    await navigate_pages(bidi_session, new_tab["context"], pages)

    result = await bidi_session.browsing_context.traverse_history(
        context=new_tab["context"], delta=-1, wait=wait
    )
    assert result == {}

    # No polling: the traversal has happened when the command returns.
    assert await current_url(new_tab["context"]) == pages[0]
    assert await evaluate(bidi_session, new_tab["context"], "location.href") == pages[0]


@pytest.mark.parametrize(
    "wait, expected_states",
    [
        ("interactive", ["interactive", "complete"]),
        ("complete", ["complete"]),
    ],
)
async def test_slow_image(
    bidi_session, configuration, current_url, new_tab, inline, url, wait, expected_states
):
    delay = 2 * configuration["timeout_multiplier"]
    image_url = url(
        "/webdriver/tests/bidi/browsing_context/support/empty.svg"
        f"?pipe=header(Cache-Control,no-store)|trickle(d{delay})"
    )
    pages = [
        inline(f"<img src='{image_url}'>", parameters=NO_STORE),
        inline("<div>page 2</div>"),
    ]
    await navigate_pages(bidi_session, new_tab["context"], pages)

    await bidi_session.browsing_context.traverse_history(
        context=new_tab["context"], delta=-1, wait=wait
    )

    assert await current_url(new_tab["context"]) == pages[0]
    ready_state = await evaluate(bidi_session, new_tab["context"], "document.readyState")
    assert ready_state in expected_states


@pytest.mark.parametrize("wait", ["none", "interactive", "complete"])
async def test_back_forward_cache(bidi_session, current_url, new_tab, inline, wait):
    pages = [
        inline("""<script>
            window.persisted = null;
            window.addEventListener("pageshow", e => window.persisted = e.persisted);
        </script>"""),
        inline("<div>page 2</div>"),
    ]
    await navigate_pages(bidi_session, new_tab["context"], pages[:1])
    await evaluate(bidi_session, new_tab["context"], "window.persisted = null")
    await navigate_pages(bidi_session, new_tab["context"], pages[1:])

    # A page restored from the back/forward cache fires no load event, so the
    # command must not wait for one.
    await bidi_session.browsing_context.traverse_history(
        context=new_tab["context"], delta=-1, wait=wait
    )

    assert await current_url(new_tab["context"]) == pages[0]
    if wait == "complete":
        # pageshow has fired, whether or not the page came from the cache.
        persisted = await evaluate(bidi_session, new_tab["context"], "window.persisted")
        assert persisted is not None


@pytest.mark.parametrize("wait", ["none", "interactive", "complete"])
async def test_fragment(bidi_session, current_url, new_tab, inline, wait):
    page = inline("<div id=foo>page</div>")
    await navigate_pages(bidi_session, new_tab["context"], [page, page + "#foo"])

    await bidi_session.browsing_context.traverse_history(
        context=new_tab["context"], delta=-1, wait=wait
    )
    assert await current_url(new_tab["context"]) == page

    await bidi_session.browsing_context.traverse_history(
        context=new_tab["context"], delta=1, wait=wait
    )
    assert await current_url(new_tab["context"]) == page + "#foo"


@pytest.mark.parametrize("wait", ["none", "interactive", "complete"])
async def test_push_state(bidi_session, current_url, new_tab, inline, wait):
    page = inline("""<script>
        window.popstates = [];
        window.addEventListener("popstate", e => window.popstates.push(e.state));
    </script>""")
    await navigate_pages(bidi_session, new_tab["context"], [page])
    await evaluate(
        bidi_session, new_tab["context"], "history.pushState('pushed', '', '#pushed')"
    )
    assert await current_url(new_tab["context"]) == page + "#pushed"

    await bidi_session.browsing_context.traverse_history(
        context=new_tab["context"], delta=-1, wait=wait
    )

    assert await current_url(new_tab["context"]) == page
    # popstate fires while the history step is applied, before the command returns.
    assert await evaluate(bidi_session, new_tab["context"], "window.popstates") == [
        {"type": "null"}
    ]


@pytest.mark.parametrize("wait", ["none", "interactive", "complete"])
async def test_delta_0(bidi_session, current_url, new_tab, inline, wait):
    page = inline("<div>page</div>")
    await navigate_pages(bidi_session, new_tab["context"], [page])

    result = await bidi_session.browsing_context.traverse_history(
        context=new_tab["context"], delta=0, wait=wait
    )
    assert result == {}
    assert await current_url(new_tab["context"]) == page


@pytest.mark.parametrize("domain", ["", "alt"], ids=["same_origin", "cross_origin"])
@pytest.mark.parametrize(
    "wait, expected_states",
    [
        ("interactive", ["interactive", "complete"]),
        ("complete", ["complete"]),
    ],
)
async def test_frame(
    bidi_session, configuration, new_tab, inline, url, domain, wait, expected_states
):
    delay = 2 * configuration["timeout_multiplier"]
    image_url = url(
        "/webdriver/tests/bidi/browsing_context/support/empty.svg"
        f"?pipe=header(Cache-Control,no-store)|trickle(d{delay})",
        domain=domain,
    )
    frame_urls = [
        inline(f"<img src='{image_url}'>", domain=domain, parameters=NO_STORE),
        inline("<div>frame 2</div>", domain=domain),
    ]
    page_url = inline(f"<iframe src='{frame_urls[0]}'></iframe>")
    await bidi_session.browsing_context.navigate(
        context=new_tab["context"], url=page_url, wait="complete"
    )
    contexts = await bidi_session.browsing_context.get_tree(root=new_tab["context"])
    frame_context = contexts[0]["children"][0]["context"]

    # Navigating the frame adds a session history entry for the frame only.
    await bidi_session.browsing_context.navigate(
        context=frame_context, url=frame_urls[1], wait="complete"
    )

    await bidi_session.browsing_context.traverse_history(
        context=new_tab["context"], delta=-1, wait=wait
    )

    contexts = await bidi_session.browsing_context.get_tree(root=new_tab["context"])
    assert contexts[0]["url"] == page_url
    assert contexts[0]["children"][0]["url"] == frame_urls[0]
    ready_state = await evaluate(bidi_session, frame_context, "document.readyState")
    assert ready_state in expected_states


@pytest.mark.parametrize("wait", ["none", "interactive", "complete"])
@pytest.mark.parametrize("accept", [True, False])
@pytest.mark.capabilities({"unhandledPromptBehavior": {"beforeUnload": "ignore"}})
async def test_beforeunload_prompt(
    bidi_session,
    current_url,
    new_tab,
    inline,
    setup_beforeunload_page,
    subscribe_events,
    wait_for_event,
    wait_for_future_safe,
    accept,
    wait,
):
    first_page = inline("<div>page 1</div>")
    await navigate_pages(bidi_session, new_tab["context"], [first_page])
    beforeunload_page = await setup_beforeunload_page(new_tab)

    await subscribe_events(events=[USER_PROMPT_OPENED_EVENT])
    on_prompt_opened = wait_for_event(USER_PROMPT_OPENED_EVENT)

    traversal = asyncio.create_task(
        bidi_session.browsing_context.traverse_history(
            context=new_tab["context"], delta=-1, wait=wait
        )
    )

    try:
        await wait_for_future_safe(on_prompt_opened)
        assert not traversal.done(), "Traversal finished before the prompt was handled"

        await bidi_session.browsing_context.handle_user_prompt(
            context=new_tab["context"], accept=accept
        )

        if accept:
            assert await wait_for_future_safe(traversal) == {}
            assert await current_url(new_tab["context"]) == first_page
        else:
            with pytest.raises(error.UnknownErrorException):
                await wait_for_future_safe(traversal)
            assert await current_url(new_tab["context"]) == beforeunload_page
    finally:
        if not traversal.done():
            traversal.cancel()


async def test_close_context_while_waiting(
    bidi_session,
    configuration,
    new_tab,
    inline,
    url,
    subscribe_events,
    wait_for_event,
    wait_for_future_safe,
):
    delay = 5 * configuration["timeout_multiplier"]
    image_url = url(
        "/webdriver/tests/bidi/browsing_context/support/empty.svg"
        f"?pipe=header(Cache-Control,no-store)|trickle(d{delay})"
    )
    pages = [
        inline(f"<img src='{image_url}'>", parameters=NO_STORE),
        inline("<div>page 2</div>"),
    ]
    await navigate_pages(bidi_session, new_tab["context"], pages)

    await subscribe_events(
        events=["browsingContext.domContentLoaded"], contexts=[new_tab["context"]]
    )
    on_dom_content_loaded = wait_for_event("browsingContext.domContentLoaded")

    traversal = asyncio.create_task(
        bidi_session.browsing_context.traverse_history(
            context=new_tab["context"], delta=-1, wait="complete"
        )
    )
    # The page is parsed but its load event waits for the slow image.
    await wait_for_future_safe(on_dom_content_loaded)
    assert not traversal.done()

    await bidi_session.browsing_context.close(context=new_tab["context"])

    with pytest.raises(error.UnknownErrorException):
        await wait_for_future_safe(traversal)
