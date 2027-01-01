import pytest

from .conftest import SOME_THEME

pytestmark = pytest.mark.asyncio


async def test_global(
    bidi_session,
    top_context,
    get_forced_colors_state,
    default_forced_colors_state,
    expected_forced_colors_state,
):
    # Apply global forced colors theme override.
    await bidi_session.emulation.set_forced_colors_mode_theme_override(
        theme=SOME_THEME,
    )
    assert await get_forced_colors_state(top_context) == \
        expected_forced_colors_state(SOME_THEME)

    # Verify newly created context inherits global override.
    another_context = await bidi_session.browsing_context.create(
        type_hint="tab"
    )
    assert await get_forced_colors_state(another_context) == \
        expected_forced_colors_state(SOME_THEME)

    # Clear global setting and verify all contexts revert to default state.
    await bidi_session.emulation.set_forced_colors_mode_theme_override(
        theme=None,
    )
    for context in [top_context, another_context]:
        assert await get_forced_colors_state(context) == \
            default_forced_colors_state
