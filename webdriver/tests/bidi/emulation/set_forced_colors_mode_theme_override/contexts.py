import pytest

from .conftest import ANOTHER_THEME, SOME_THEME

pytestmark = pytest.mark.asyncio


async def test_contexts(
    bidi_session,
    new_tab,
    top_context,
    get_forced_colors_state,
    default_forced_colors_state,
    expected_forced_colors_state,
):
    # Apply forced colors theme override to new_tab only.
    await bidi_session.emulation.set_forced_colors_mode_theme_override(
        contexts=[new_tab["context"]],
        theme=SOME_THEME,
    )
    assert await get_forced_colors_state(new_tab) == \
        expected_forced_colors_state(SOME_THEME)
    assert await get_forced_colors_state(top_context) == \
        default_forced_colors_state

    # Verify newly created context remains in default state.
    another_context = await bidi_session.browsing_context.create(
        type_hint="tab"
    )
    assert await get_forced_colors_state(another_context) == \
        default_forced_colors_state

    # Clear context-scoped override and verify all contexts revert to default.
    await bidi_session.emulation.set_forced_colors_mode_theme_override(
        contexts=[new_tab["context"]],
        theme=None,
    )
    for context in [new_tab, top_context, another_context]:
        assert await get_forced_colors_state(context) == \
            default_forced_colors_state


@pytest.mark.parametrize("domain", ["", "alt"], ids=["same_origin", "cross_origin"])
async def test_iframe(
    bidi_session,
    new_tab,
    url,
    create_iframe,
    domain,
    get_forced_colors_state,
    wait_for_forced_colors_state,
    default_forced_colors_state,
    expected_forced_colors_state,
):
    # Apply forced colors theme override to parent context.
    await bidi_session.emulation.set_forced_colors_mode_theme_override(
        contexts=[new_tab["context"]],
        theme=SOME_THEME,
    )
    assert await get_forced_colors_state(new_tab) == \
        expected_forced_colors_state(SOME_THEME)

    # Verify child iframe inherits the override from the top-level context.
    iframe = await create_iframe(new_tab, url("/", domain=domain))
    await wait_for_forced_colors_state(
        iframe, expected_forced_colors_state(SOME_THEME))

    # Clear parent context override and verify both parent and iframe revert
    # to default.
    await bidi_session.emulation.set_forced_colors_mode_theme_override(
        contexts=[new_tab["context"]],
        theme=None,
    )
    assert await get_forced_colors_state(new_tab) == \
        default_forced_colors_state
    await wait_for_forced_colors_state(iframe, default_forced_colors_state)


@pytest.mark.parametrize("domain", ["", "alt"], ids=["same_origin", "cross_origin"])
async def test_existing_nested_iframes(
    bidi_session,
    new_tab,
    url,
    create_iframe,
    domain,
    get_forced_colors_state,
    wait_for_forced_colors_state,
    default_forced_colors_state,
    expected_forced_colors_state,
):
    iframe = await create_iframe(new_tab, url("/", domain=domain))
    nested_iframe = await create_iframe(iframe, url("/"))

    for theme, expected in [
        (SOME_THEME, expected_forced_colors_state(SOME_THEME)),
        (None, default_forced_colors_state),
    ]:
        await bidi_session.emulation.set_forced_colors_mode_theme_override(
            contexts=[new_tab["context"]],
            theme=theme,
        )
        assert await get_forced_colors_state(new_tab) == expected
        for context in [nested_iframe, iframe]:
            await wait_for_forced_colors_state(context, expected)


async def test_overrides_user_contexts(
    bidi_session,
    affected_user_context,
    get_forced_colors_state,
    default_forced_colors_state,
    expected_forced_colors_state,
):
    context_in_user_context = await bidi_session.browsing_context.create(
        user_context=affected_user_context,
        type_hint="tab",
    )

    # Set override at both browsing context and user context levels.
    await bidi_session.emulation.set_forced_colors_mode_theme_override(
        contexts=[context_in_user_context["context"]],
        theme=SOME_THEME,
    )
    await bidi_session.emulation.set_forced_colors_mode_theme_override(
        user_contexts=[affected_user_context],
        theme=ANOTHER_THEME,
    )
    assert await get_forced_colors_state(context_in_user_context) == \
        expected_forced_colors_state(SOME_THEME)

    # Clear context-level setting and verify fallback to user-context setting.
    await bidi_session.emulation.set_forced_colors_mode_theme_override(
        contexts=[context_in_user_context["context"]],
        theme=None,
    )
    assert await get_forced_colors_state(context_in_user_context) == \
        expected_forced_colors_state(ANOTHER_THEME)

    # Clear user-context setting and verify fallback to default state.
    await bidi_session.emulation.set_forced_colors_mode_theme_override(
        user_contexts=[affected_user_context],
        theme=None,
    )
    assert await get_forced_colors_state(context_in_user_context) == \
        default_forced_colors_state


async def test_overrides_global(
    bidi_session,
    new_tab,
    get_forced_colors_state,
    default_forced_colors_state,
    expected_forced_colors_state,
):
    # Set override at both browsing context and global levels.
    await bidi_session.emulation.set_forced_colors_mode_theme_override(
        contexts=[new_tab["context"]],
        theme=SOME_THEME,
    )
    await bidi_session.emulation.set_forced_colors_mode_theme_override(
        theme=ANOTHER_THEME,
    )
    assert await get_forced_colors_state(new_tab) == \
        expected_forced_colors_state(SOME_THEME)

    # Clear context-level setting and verify fallback to global setting.
    await bidi_session.emulation.set_forced_colors_mode_theme_override(
        contexts=[new_tab["context"]],
        theme=None,
    )
    assert await get_forced_colors_state(new_tab) == \
        expected_forced_colors_state(ANOTHER_THEME)

    # Clear global setting and verify fallback to default state.
    await bidi_session.emulation.set_forced_colors_mode_theme_override(
        theme=None,
    )
    assert await get_forced_colors_state(new_tab) == \
        default_forced_colors_state
