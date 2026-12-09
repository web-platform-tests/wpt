import pytest

from . import (
    PNG_DATA_URL,
    csp_page_url,
    get_window_value,
    inline_script_ran,
    is_csp_bypassed,
    meta_csp_page_url,
    navigate,
)

pytestmark = pytest.mark.asyncio


async def test_header_policy_enforced_by_default(bidi_session, new_tab, url):
    assert await is_csp_bypassed(bidi_session, new_tab, csp_page_url(url)) is False


async def test_header_policy(bidi_session, new_tab, url):
    await bidi_session.browsing_context.set_bypass_csp(
        bypass=True, contexts=[new_tab["context"]]
    )
    assert await is_csp_bypassed(bidi_session, new_tab, csp_page_url(url)) is True


async def test_meta_policy(bidi_session, new_tab, inline):
    page = meta_csp_page_url(inline)
    assert await is_csp_bypassed(bidi_session, new_tab, page) is False

    await bidi_session.browsing_context.set_bypass_csp(
        bypass=True, contexts=[new_tab["context"]]
    )
    assert await is_csp_bypassed(bidi_session, new_tab, page) is True


@pytest.mark.parametrize(
    "expression",
    ['eval("1 + 2")', 'new Function("return 1 + 2")()'],
    ids=["eval", "new Function"],
)
async def test_string_evaluation(bidi_session, new_tab, url, expression):
    # The policy allows the inline script but not string evaluation.
    content = f"""<script>
      try {{
        window.evalResult = {expression};
      }} catch (e) {{
        window.evalResult = e.name;
      }}
    </script>"""
    page = csp_page_url(url, policy="script-src 'unsafe-inline'", content=content)

    await navigate(bidi_session, new_tab, page)
    result = await get_window_value(bidi_session, new_tab, "window.evalResult")
    assert result == {"type": "string", "value": "EvalError"}

    await bidi_session.browsing_context.set_bypass_csp(
        bypass=True, contexts=[new_tab["context"]]
    )

    await navigate(bidi_session, new_tab, page)
    result = await get_window_value(bidi_session, new_tab, "window.evalResult")
    assert result == {"type": "number", "value": 3}


async def test_img_src(bidi_session, new_tab, url):
    page = csp_page_url(
        url, policy="img-src 'none'", content=f"<img src='{PNG_DATA_URL}'>"
    )
    expression = "document.querySelector('img').naturalWidth"

    await navigate(bidi_session, new_tab, page)
    result = await get_window_value(bidi_session, new_tab, expression)
    assert result == {"type": "number", "value": 0}

    await bidi_session.browsing_context.set_bypass_csp(
        bypass=True, contexts=[new_tab["context"]]
    )

    await navigate(bidi_session, new_tab, page)
    result = await get_window_value(bidi_session, new_tab, expression)
    assert result == {"type": "number", "value": 1}


async def test_cross_origin_iframe(bidi_session, new_tab, inline, url):
    frame_url = csp_page_url(url, domain="alt")
    page = inline(f"<iframe src='{frame_url}'></iframe>")

    async def frame_script_ran():
        await navigate(bidi_session, new_tab, page)
        contexts = await bidi_session.browsing_context.get_tree(
            root=new_tab["context"]
        )
        assert len(contexts[0]["children"]) == 1
        return await inline_script_ran(bidi_session, contexts[0]["children"][0])

    assert await frame_script_ran() is False

    await bidi_session.browsing_context.set_bypass_csp(
        bypass=True, contexts=[new_tab["context"]]
    )

    assert await frame_script_ran() is True


async def test_global(bidi_session, new_tab, url):
    await bidi_session.browsing_context.set_bypass_csp(bypass=True)
    try:
        assert await is_csp_bypassed(bidi_session, new_tab, csp_page_url(url)) is True

        new_context = await bidi_session.browsing_context.create(type_hint="tab")
        try:
            assert (
                await is_csp_bypassed(bidi_session, new_context, csp_page_url(url))
                is True
            )
        finally:
            await bidi_session.browsing_context.close(context=new_context["context"])
    finally:
        await bidi_session.browsing_context.set_bypass_csp(bypass=None)

    assert await is_csp_bypassed(bidi_session, new_tab, csp_page_url(url)) is False
