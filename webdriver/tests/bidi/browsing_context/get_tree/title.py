import pytest
from webdriver.bidi.modules.script import ContextTarget

from .. import find_context_info

pytestmark = pytest.mark.asyncio

USER_PROMPT_OPENED_EVENT = "browsingContext.userPromptOpened"


@pytest.mark.parametrize("type_hint", ["tab", "window"])
async def test_top_level_context(bidi_session, inline, type_hint):
    # Exercise both tab and window top-level traversables.
    new_context = await bidi_session.browsing_context.create(type_hint=type_hint)
    # Wait for load so the parsed title is active.
    await bidi_session.browsing_context.navigate(
        context=new_context["context"],
        url=inline("<title>Some title</title>"),
        wait="complete",
    )

    # Isolate this context via root to avoid ordering assumptions.
    contexts = await bidi_session.browsing_context.get_tree(root=new_context["context"])

    # Top-level traversables report their active document's title.
    assert contexts[0]["title"] == "Some title"


async def test_initial_about_blank(bidi_session, new_tab):
    # Query the fresh tab before any navigation leaves initial about:blank.
    contexts = await bidi_session.browsing_context.get_tree(root=new_tab["context"])

    # Initial about:blank has no title element, so title is empty.
    assert contexts[0]["title"] == ""


async def test_without_title(bidi_session, new_tab, inline):
    # Start from a titled document to catch stale title caches.
    await bidi_session.browsing_context.navigate(
        context=new_tab["context"],
        url=inline("<title>Initial</title>"),
        wait="complete",
    )
    # Navigate to a title-less document to test empty title without URL fallback.
    await bidi_session.browsing_context.navigate(
        context=new_tab["context"], url=inline("<div>foo</div>"), wait="complete"
    )

    # Isolate this tab via root to read its updated info.
    contexts = await bidi_session.browsing_context.get_tree(root=new_tab["context"])

    # Missing title must yield empty string, not the prior title or URL.
    assert contexts[0]["title"] == ""


async def test_strip_and_collapse(bidi_session, new_tab, inline):
    # Include leading, trailing, and mixed ASCII whitespace to test normalization.
    await bidi_session.browsing_context.navigate(
        context=new_tab["context"],
        url=inline("<title>   a b\tc\nd\t \n e\t\n </title>"),
        wait="complete",
    )

    # Isolate this tab via root to read its normalized title.
    contexts = await bidi_session.browsing_context.get_tree(root=new_tab["context"])

    # Matches the Document.title getter, not raw title element text.
    assert contexts[0]["title"] == "a b c d e"


async def test_after_modification(bidi_session, new_tab, inline):
    # Establish a load-time title so load-only caches fail after mutation.
    await bidi_session.browsing_context.navigate(
        context=new_tab["context"],
        url=inline("<title>Initial</title>"),
        wait="complete",
    )

    # Mutate the title post-load to catch stale load-time caches.
    await bidi_session.script.evaluate(
        expression="document.title = 'Updated'",
        target=ContextTarget(new_tab["context"]),
        await_promise=False,
    )

    # Isolate this tab via root to read the live title.
    contexts = await bidi_session.browsing_context.get_tree(root=new_tab["context"])

    # Report the live title, not the load-time one.
    assert contexts[0]["title"] == "Updated"

    # Clear the title to catch caches that ignore empty updates.
    await bidi_session.script.evaluate(
        expression="document.title = ''",
        target=ContextTarget(new_tab["context"]),
        await_promise=False,
    )

    # Re-query to verify the cleared title propagated.
    contexts = await bidi_session.browsing_context.get_tree(root=new_tab["context"])

    # Clearing document.title must report empty string.
    assert contexts[0]["title"] == ""


@pytest.mark.parametrize("domain", ["", "alt"], ids=["same_origin", "cross_origin"])
async def test_iframe(bidi_session, new_tab, inline, create_iframe, domain):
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

    # Query the full tab tree to inspect both parent and child entries.
    contexts = await bidi_session.browsing_context.get_tree(root=new_tab["context"])

    # Child title must not overwrite the top-level title.
    assert contexts[0]["title"] == "Top title"
    # Confirm we inspect the created iframe entry.
    assert contexts[0]["children"][0]["context"] == iframe["context"]
    # Child navigables omit the field.
    assert "title" not in contexts[0]["children"][0]


@pytest.mark.parametrize("domain", ["", "alt"], ids=["same_origin", "cross_origin"])
async def test_iframe_as_root(bidi_session, new_tab, inline, create_iframe, domain):
    # Leave opaque about:blank so domain="" is genuinely same-origin.
    await bidi_session.browsing_context.navigate(
        context=new_tab["context"],
        url=inline("<title>Top title</title>"),
        wait="complete",
    )
    # Give the iframe a title it could leak when returned at tree root.
    iframe = await create_iframe(
        new_tab, inline("<title>Iframe title</title>", domain=domain)
    )

    # Make the iframe the getTree root to catch root-vs-top-level confusion.
    contexts = await bidi_session.browsing_context.get_tree(root=iframe["context"])

    # Tree root is still a child navigable, so no title.
    assert "title" not in contexts[0]


async def test_multiple_top_level_contexts(bidi_session, new_tab, inline):
    # Give the first tab a distinct title to detect cross-tab mix-ups.
    await bidi_session.browsing_context.navigate(
        context=new_tab["context"], url=inline("<title>First</title>"), wait="complete"
    )
    # Open a second tab so getTree must map multiple top-level titles.
    new_context = await bidi_session.browsing_context.create(type_hint="tab")
    # Give the second tab a distinct title to verify per-tab isolation.
    await bidi_session.browsing_context.navigate(
        context=new_context["context"],
        url=inline("<title>Second</title>"),
        wait="complete",
    )

    # Omit root to verify the full top-level list carries each title.
    contexts = await bidi_session.browsing_context.get_tree()

    # Look up by ID because getTree order is not tested here.
    first_info = find_context_info(contexts, new_tab["context"])
    # Fail cleanly if the first tab is missing from the tree.
    assert first_info is not None
    # First tab must report its own title.
    assert first_info["title"] == "First"

    # Look up by ID too, without assuming getTree order.
    second_info = find_context_info(contexts, new_context["context"])
    # Fail cleanly if the second tab is missing from the tree.
    assert second_info is not None
    # Second tab must report its own title.
    assert second_info["title"] == "Second"


# Keep the alert open instead of auto-dismissing it.
@pytest.mark.capabilities({"unhandledPromptBehavior": {"default": "ignore"}})
async def test_user_prompt_open(
    bidi_session,
    new_tab,
    inline,
    subscribe_events,
    wait_for_event,
    wait_for_future_safe,
):
    # Wait for load so the title is settled before the alert blocks script.
    await bidi_session.browsing_context.navigate(
        context=new_tab["context"],
        url=inline("<title>Some title</title>"),
        wait="complete",
    )

    # Subscribe to detect when the modal prompt is open.
    await subscribe_events([USER_PROMPT_OPENED_EVENT])
    # Register listener before scheduling the alert so the event is not missed.
    on_prompt_opened = wait_for_event(USER_PROMPT_OPENED_EVENT)

    # Defer alert via setTimeout so evaluate resolves instead of blocking.
    await bidi_session.script.evaluate(
        expression="setTimeout(() => window.alert('test'), 0)",
        target=ContextTarget(new_tab["context"]),
        await_promise=False,
    )
    # Wait until the alert is open and blocking the page.
    await wait_for_future_safe(on_prompt_opened)

    # Query the tree while the prompt blocks page scripts.
    contexts = await bidi_session.browsing_context.get_tree(root=new_tab["context"])

    # Title stays readable without running page script.
    assert contexts[0]["title"] == "Some title"
