import pytest

from .conftest import FORCED_COLORS_PALETTES

pytestmark = pytest.mark.asyncio


@pytest.mark.parametrize("theme", ["light", "dark"])
async def test_media_features(
    bidi_session,
    top_context,
    get_forced_colors_state,
    default_forced_colors_state,
    expected_forced_colors_state,
    theme,
):
    await bidi_session.emulation.set_forced_colors_mode_theme_override(
        contexts=[top_context["context"]],
        theme=theme,
    )
    assert await get_forced_colors_state(top_context) == \
        expected_forced_colors_state(theme)

    await bidi_session.emulation.set_forced_colors_mode_theme_override(
        contexts=[top_context["context"]],
        theme=None,
    )
    assert await get_forced_colors_state(top_context) == \
        default_forced_colors_state


@pytest.mark.parametrize("theme", ["light", "dark"])
@pytest.mark.parametrize("keyword", sorted(FORCED_COLORS_PALETTES["light"]))
async def test_system_colors(
    bidi_session,
    top_context,
    get_system_color,
    theme,
    keyword,
):
    await bidi_session.emulation.set_forced_colors_mode_theme_override(
        contexts=[top_context["context"]],
        theme=theme,
    )
    assert await get_system_color(top_context, keyword) == \
        FORCED_COLORS_PALETTES[theme][keyword]


async def test_switch_theme(
    bidi_session,
    top_context,
    get_forced_colors_state,
    expected_forced_colors_state,
):
    for theme in ["light", "dark", "light"]:
        await bidi_session.emulation.set_forced_colors_mode_theme_override(
            contexts=[top_context["context"]],
            theme=theme,
        )
        assert await get_forced_colors_state(top_context) == \
            expected_forced_colors_state(theme)


async def test_persists_on_navigation(
    bidi_session,
    new_tab,
    inline,
    get_forced_colors_state,
    expected_forced_colors_state,
):
    await bidi_session.emulation.set_forced_colors_mode_theme_override(
        contexts=[new_tab["context"]],
        theme="dark",
    )

    await bidi_session.browsing_context.navigate(
        context=new_tab["context"],
        url=inline("<div>foo</div>"),
        wait="complete",
    )
    assert await get_forced_colors_state(new_tab) == \
        expected_forced_colors_state("dark")
