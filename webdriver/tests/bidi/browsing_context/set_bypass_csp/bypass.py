import pytest

from webdriver.bidi.modules.script import ContextTarget

from . import (
    csp_page_url,
    inline_script_ran,
    is_csp_bypassed,
    meta_csp_page_url,
    set_bypass_csp,
)

pytestmark = pytest.mark.asyncio


async def test_header_policy_enforced_by_default(bidi_session, new_tab, url):
    assert await is_csp_bypassed(bidi_session, new_tab, csp_page_url(url)) is False


async def test_contexts(bidi_session, new_tab, url):
    other_tab = await bidi_session.browsing_context.create(type_hint="tab")

    await set_bypass_csp(bidi_session, True, contexts=[new_tab["context"]])

    assert await is_csp_bypassed(bidi_session, new_tab, csp_page_url(url)) is True
    assert await is_csp_bypassed(bidi_session, other_tab, csp_page_url(url)) is False


async def test_reset_with_null(bidi_session, new_tab, url):
    await set_bypass_csp(bidi_session, True, contexts=[new_tab["context"]])
    assert await is_csp_bypassed(bidi_session, new_tab, csp_page_url(url)) is True

    await set_bypass_csp(bidi_session, None, contexts=[new_tab["context"]])
    assert await is_csp_bypassed(bidi_session, new_tab, csp_page_url(url)) is False


async def test_meta_policy(bidi_session, new_tab, inline):
    page = meta_csp_page_url(inline)
    assert await is_csp_bypassed(bidi_session, new_tab, page) is False

    await set_bypass_csp(bidi_session, True, contexts=[new_tab["context"]])
    assert await is_csp_bypassed(bidi_session, new_tab, page) is True


async def test_eval_allowed(bidi_session, new_tab, url):
    content = """<script>
      window.inlineScriptRan = true;
      try {
        window.evalResult = eval("1 + 2");
      } catch (e) {
        window.evalResult = e.name;
      }
    </script>"""
    await set_bypass_csp(bidi_session, True, contexts=[new_tab["context"]])
    await bidi_session.browsing_context.navigate(
        context=new_tab["context"],
        url=csp_page_url(url, policy="script-src 'unsafe-inline'", content=content),
        wait="complete",
    )

    result = await bidi_session.script.evaluate(
        expression="window.evalResult",
        target=ContextTarget(new_tab["context"]),
        await_promise=False,
    )
    assert result == {"type": "number", "value": 3}


async def test_iframe(bidi_session, new_tab, inline, url):
    frame_url = csp_page_url(url, domain="alt")
    page = inline(f"<iframe src='{frame_url}'></iframe>")

    await set_bypass_csp(bidi_session, True, contexts=[new_tab["context"]])
    await bidi_session.browsing_context.navigate(
        context=new_tab["context"], url=page, wait="complete"
    )

    contexts = await bidi_session.browsing_context.get_tree(root=new_tab["context"])
    assert len(contexts[0]["children"]) == 1
    frame = contexts[0]["children"][0]

    assert await inline_script_ran(bidi_session, frame) is True


async def test_user_contexts(bidi_session, create_user_context, url):
    user_context = await create_user_context()
    context_in_user_context = await bidi_session.browsing_context.create(
        user_context=user_context, type_hint="tab"
    )
    context_in_default = await bidi_session.browsing_context.create(
        type_hint="tab"
    )

    await set_bypass_csp(bidi_session, True, userContexts=[user_context])

    assert (
        await is_csp_bypassed(bidi_session, context_in_user_context, csp_page_url(url))
        is True
    )
    assert (
        await is_csp_bypassed(bidi_session, context_in_default, csp_page_url(url))
        is False
    )

    # Contexts created later in the user context are bypassed too.
    new_context_in_user_context = await bidi_session.browsing_context.create(
        user_context=user_context, type_hint="tab"
    )
    assert (
        await is_csp_bypassed(
            bidi_session, new_context_in_user_context, csp_page_url(url)
        )
        is True
    )

    await set_bypass_csp(bidi_session, None, userContexts=[user_context])
    assert (
        await is_csp_bypassed(bidi_session, context_in_user_context, csp_page_url(url))
        is False
    )


async def test_global(bidi_session, new_tab, url):
    await set_bypass_csp(bidi_session, True)
    try:
        assert await is_csp_bypassed(bidi_session, new_tab, csp_page_url(url)) is True

        new_context = await bidi_session.browsing_context.create(type_hint="tab")
        assert (
            await is_csp_bypassed(bidi_session, new_context, csp_page_url(url))
            is True
        )
    finally:
        await set_bypass_csp(bidi_session, None)

    assert await is_csp_bypassed(bidi_session, new_tab, csp_page_url(url)) is False


async def test_context_value_wins_over_reset_user_context(
    bidi_session, create_user_context, url
):
    user_context = await create_user_context()
    context = await bidi_session.browsing_context.create(
        user_context=user_context, type_hint="tab"
    )

    await set_bypass_csp(bidi_session, True, contexts=[context["context"]])
    await set_bypass_csp(bidi_session, None, userContexts=[user_context])

    assert await is_csp_bypassed(bidi_session, context, csp_page_url(url)) is True
