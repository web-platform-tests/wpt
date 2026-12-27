import pytest
from webdriver.bidi.modules.script import ContextTarget

from .. import find_context_info

pytestmark = pytest.mark.asyncio

USER_PROMPT_OPENED_EVENT = "browsingContext.userPromptOpened"


async def test_top_level_context(bidi_session, new_tab, inline):
    # Wait for load so the parsed title is active.
    await bidi_session.browsing_context.navigate(
        context=new_tab["context"],
        url=inline("<title>Some title</title>"),
        wait="complete",
    )

    # Isolate this context via root to avoid ordering assumptions.
    contexts = await bidi_session.browsing_context.get_tree(root=new_tab["context"])

    # Top-level traversables report their active document's title.
    assert contexts[0]["title"] == "Some title"


async def test_initial_about_blank(bidi_session, new_tab):
    # Query the fresh tab before any navigation leaves initial about:blank.
    contexts = await bidi_session.browsing_context.get_tree(root=new_tab["context"])

    # Initial about:blank has no title element, so title is empty.
    assert contexts[0]["title"] == ""


async def test_normalization(bidi_session, new_tab, inline):
    # Include ASCII whitespace and U+00A0 to verify only ASCII whitespace collapses.
    await bidi_session.browsing_context.navigate(
        context=new_tab["context"],
        url=inline("<title>   a b\tc\nd\t \n e\u00a0\u00a0f\t\n </title>"),
        wait="complete",
    )

    # Isolate this tab via root to read its normalized title.
    contexts = await bidi_session.browsing_context.get_tree(root=new_tab["context"])

    # Matches Document.title: ASCII whitespace collapses, U+00A0 stays intact.
    assert contexts[0]["title"] == "a b c d e\u00a0\u00a0f"


async def test_after_modification(bidi_session, new_tab, inline):
    # Establish a load-time title so post-load updates can be distinguished.
    await bidi_session.browsing_context.navigate(
        context=new_tab["context"],
        url=inline("<title>Initial</title>"),
        wait="complete",
    )

    # Update document.title after load to test dynamic title changes.
    await bidi_session.script.evaluate(
        expression="document.title = 'Updated'",
        target=ContextTarget(new_tab["context"]),
        await_promise=False,
    )

    # Isolate this tab via root to read the live title.
    contexts = await bidi_session.browsing_context.get_tree(root=new_tab["context"])

    # Report the current Document.title, not the load-time one.
    assert contexts[0]["title"] == "Updated"


@pytest.mark.parametrize("domain", ["", "alt"], ids=["same_origin", "cross_origin"])
async def test_iframe(bidi_session, new_tab, inline, iframe, domain):
    # Serve both frames over the test host so domain="" is genuinely same-origin.
    url = inline(
        f"<title>Top title</title>{iframe('<title>Iframe title</title>', domain=domain)}"
    )
    # Wait for load so the nested iframe's document and title are ready.
    await bidi_session.browsing_context.navigate(
        context=new_tab["context"], url=url, wait="complete"
    )

    # Query the full tab tree to inspect both parent and child entries.
    contexts = await bidi_session.browsing_context.get_tree(root=new_tab["context"])

    # Child title must not overwrite the top-level title.
    assert contexts[0]["title"] == "Top title"
    # Confirm the single expected iframe child is present.
    assert len(contexts[0]["children"]) == 1
    # Child navigables omit the field.
    assert "title" not in contexts[0]["children"][0]


@pytest.mark.parametrize("domain", ["", "alt"], ids=["same_origin", "cross_origin"])
async def test_iframe_as_root(bidi_session, new_tab, inline, iframe, domain):
    # Serve both frames over the test host so domain="" is genuinely same-origin.
    url = inline(
        f"<title>Top title</title>{iframe('<title>Iframe title</title>', domain=domain)}"
    )
    # Wait for load so the nested iframe's document and title are ready.
    await bidi_session.browsing_context.navigate(
        context=new_tab["context"], url=url, wait="complete"
    )

    # Fetch the iframe's context ID to pass it as the getTree root.
    top_contexts = await bidi_session.browsing_context.get_tree(
        root=new_tab["context"]
    )
    # Make the iframe the getTree root to catch root-vs-top-level confusion.
    contexts = await bidi_session.browsing_context.get_tree(
        root=top_contexts[0]["children"][0]["context"]
    )

    # Tree root is still a child navigable, so no title.
    assert "title" not in contexts[0]


async def test_multiple_top_level_contexts(bidi_session, new_tab, inline):
    # Give the first tab a distinct title to detect cross-tab mix-ups.
    await bidi_session.browsing_context.navigate(
        context=new_tab["context"], url=inline("<title>First</title>"), wait="complete"
    )
    # Open a second tab so getTree must map multiple top-level titles.
    new_context = await bidi_session.browsing_context.create(type_hint="tab")
    try:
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
        assert first_info is not None, "Missing context info for first tab"
        # First tab must report its own title.
        assert first_info["title"] == "First"

        # Look up by ID too, without assuming getTree order.
        second_info = find_context_info(contexts, new_context["context"])
        # Fail cleanly if the second tab is missing from the tree.
        assert second_info is not None, "Missing context info for second tab"
        # Second tab must report its own title.
        assert second_info["title"] == "Second"
    finally:
        # Remove the extra tab even when an assertion fails.
        await bidi_session.browsing_context.close(context=new_context["context"])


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
