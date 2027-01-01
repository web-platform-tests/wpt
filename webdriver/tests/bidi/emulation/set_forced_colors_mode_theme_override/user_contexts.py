import pytest

from .conftest import ANOTHER_THEME, SOME_THEME

pytestmark = pytest.mark.asyncio


async def test_user_contexts(
    bidi_session,
    affected_user_context,
    not_affected_user_context,
    get_forced_colors_state,
    default_forced_colors_state,
    expected_forced_colors_state,
):
    context_in_user_context = await bidi_session.browsing_context.create(
        user_context=affected_user_context,
        type_hint="tab",
    )
    context_in_other_user_context = await bidi_session.browsing_context.create(
        user_context=not_affected_user_context,
        type_hint="tab",
    )

    # Apply forced colors theme override to affected_user_context.
    await bidi_session.emulation.set_forced_colors_mode_theme_override(
        user_contexts=[affected_user_context],
        theme=SOME_THEME,
    )
    assert await get_forced_colors_state(context_in_user_context) == \
        expected_forced_colors_state(SOME_THEME)
    assert await get_forced_colors_state(context_in_other_user_context) == \
        default_forced_colors_state

    # Verify newly created context in affected_user_context inherits override.
    another_context_in_user_context = (
        await bidi_session.browsing_context.create(
            user_context=affected_user_context,
            type_hint="tab",
        )
    )
    assert await get_forced_colors_state(another_context_in_user_context) == \
        expected_forced_colors_state(SOME_THEME)

    # Verify newly created context in not_affected_user_context stays default.
    another_context_in_other_user_context = (
        await bidi_session.browsing_context.create(
            user_context=not_affected_user_context,
            type_hint="tab",
        )
    )
    assert await get_forced_colors_state(
        another_context_in_other_user_context
    ) == default_forced_colors_state

    # Clear user context setting and verify all contexts revert to default.
    await bidi_session.emulation.set_forced_colors_mode_theme_override(
        user_contexts=[affected_user_context],
        theme=None,
    )
    for context in [
        context_in_user_context,
        another_context_in_user_context,
        context_in_other_user_context,
        another_context_in_other_user_context,
    ]:
        assert await get_forced_colors_state(context) == \
            default_forced_colors_state


async def test_overrides_global(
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

    # Set override at both user context and global levels.
    await bidi_session.emulation.set_forced_colors_mode_theme_override(
        user_contexts=[affected_user_context],
        theme=SOME_THEME,
    )
    await bidi_session.emulation.set_forced_colors_mode_theme_override(
        theme=ANOTHER_THEME,
    )
    assert await get_forced_colors_state(context_in_user_context) == \
        expected_forced_colors_state(SOME_THEME)

    # Clear user-context setting and verify fallback to global setting.
    await bidi_session.emulation.set_forced_colors_mode_theme_override(
        user_contexts=[affected_user_context],
        theme=None,
    )
    assert await get_forced_colors_state(context_in_user_context) == \
        expected_forced_colors_state(ANOTHER_THEME)

    # Clear global setting and verify fallback to default state.
    await bidi_session.emulation.set_forced_colors_mode_theme_override(
        theme=None,
    )
    assert await get_forced_colors_state(context_in_user_context) == \
        default_forced_colors_state
