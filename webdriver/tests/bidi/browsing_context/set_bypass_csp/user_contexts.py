import pytest

from . import csp_page_url, is_csp_bypassed

pytestmark = pytest.mark.asyncio


async def test_user_contexts(bidi_session, create_user_context, new_tab, url):
    user_context = await create_user_context()
    context_in_user_context = await bidi_session.browsing_context.create(
        user_context=user_context, type_hint="tab"
    )

    await bidi_session.browsing_context.set_bypass_csp(
        bypass=True, user_contexts=[user_context]
    )

    assert (
        await is_csp_bypassed(bidi_session, context_in_user_context, csp_page_url(url))
        is True
    )
    # The default user context is not affected.
    assert await is_csp_bypassed(bidi_session, new_tab, csp_page_url(url)) is False

    # Contexts created later in the user context are bypassed too.
    another_context_in_user_context = await bidi_session.browsing_context.create(
        user_context=user_context, type_hint="tab"
    )
    assert (
        await is_csp_bypassed(
            bidi_session, another_context_in_user_context, csp_page_url(url)
        )
        is True
    )

    await bidi_session.browsing_context.set_bypass_csp(
        bypass=None, user_contexts=[user_context]
    )
    assert (
        await is_csp_bypassed(bidi_session, context_in_user_context, csp_page_url(url))
        is False
    )


async def test_set_to_default_user_context(
    bidi_session, create_user_context, new_tab, url
):
    user_context = await create_user_context()
    context_in_user_context = await bidi_session.browsing_context.create(
        user_context=user_context, type_hint="tab"
    )

    await bidi_session.browsing_context.set_bypass_csp(
        bypass=True, user_contexts=["default"]
    )
    try:
        assert await is_csp_bypassed(bidi_session, new_tab, csp_page_url(url)) is True
        assert (
            await is_csp_bypassed(
                bidi_session, context_in_user_context, csp_page_url(url)
            )
            is False
        )
    finally:
        await bidi_session.browsing_context.set_bypass_csp(
            bypass=None, user_contexts=["default"]
        )


async def test_context_value_wins_over_reset_user_context(
    bidi_session, create_user_context, url
):
    user_context = await create_user_context()
    context = await bidi_session.browsing_context.create(
        user_context=user_context, type_hint="tab"
    )

    await bidi_session.browsing_context.set_bypass_csp(
        bypass=True, contexts=[context["context"]]
    )
    await bidi_session.browsing_context.set_bypass_csp(
        bypass=None, user_contexts=[user_context]
    )

    assert await is_csp_bypassed(bidi_session, context, csp_page_url(url)) is True


async def test_reset_context_falls_back_to_user_context(
    bidi_session, create_user_context, url
):
    user_context = await create_user_context()
    context = await bidi_session.browsing_context.create(
        user_context=user_context, type_hint="tab"
    )

    await bidi_session.browsing_context.set_bypass_csp(
        bypass=True, user_contexts=[user_context]
    )
    # Resetting the context's own value leaves the user context's value in
    # effect.
    await bidi_session.browsing_context.set_bypass_csp(
        bypass=None, contexts=[context["context"]]
    )

    assert await is_csp_bypassed(bidi_session, context, csp_page_url(url)) is True
