import pytest
import pytest_asyncio

from tests.support.sync import AsyncPoll
from webdriver.bidi.modules.script import ContextTarget

SOME_THEME = "dark"
ANOTHER_THEME = "light"

# The forced colors palettes that the user agent must use when emulating
# forced colors mode, see
# https://www.w3.org/TR/css-color-adjust-1/#forced
# https://www.w3.org/TR/css-color-adjust-1/#forced-color-palettes
# `Mark` and `MarkText` are intentionally not adjusted.
FORCED_COLORS_PALETTES = {
    "light": {
        "AccentColor": "rgb(255, 255, 255)",
        "AccentColorText": "rgb(0, 0, 0)",
        "ActiveText": "rgb(0, 0, 159)",
        "ButtonBorder": "rgb(0, 0, 0)",
        "ButtonFace": "rgb(255, 255, 255)",
        "ButtonText": "rgb(0, 0, 0)",
        "Canvas": "rgb(255, 255, 255)",
        "CanvasText": "rgb(0, 0, 0)",
        "Field": "rgb(255, 255, 255)",
        "FieldText": "rgb(0, 0, 0)",
        "GrayText": "rgb(96, 0, 0)",
        "Highlight": "rgb(55, 0, 110)",
        "HighlightText": "rgb(255, 255, 255)",
        "LinkText": "rgb(0, 0, 159)",
        "SelectedItem": "rgb(55, 0, 110)",
        "SelectedItemText": "rgb(255, 255, 255)",
        "VisitedText": "rgb(0, 0, 159)",
    },
    "dark": {
        "AccentColor": "rgb(0, 0, 0)",
        "AccentColorText": "rgb(255, 255, 255)",
        "ActiveText": "rgb(255, 255, 0)",
        "ButtonBorder": "rgb(255, 255, 255)",
        "ButtonFace": "rgb(0, 0, 0)",
        "ButtonText": "rgb(255, 255, 255)",
        "Canvas": "rgb(0, 0, 0)",
        "CanvasText": "rgb(255, 255, 255)",
        "Field": "rgb(0, 0, 0)",
        "FieldText": "rgb(255, 255, 255)",
        "GrayText": "rgb(63, 242, 63)",
        "Highlight": "rgb(26, 235, 255)",
        "HighlightText": "rgb(0, 0, 0)",
        "LinkText": "rgb(255, 255, 0)",
        "SelectedItem": "rgb(26, 235, 255)",
        "SelectedItemText": "rgb(0, 0, 0)",
        "VisitedText": "rgb(255, 255, 0)",
    },
}


@pytest_asyncio.fixture
async def get_system_color(bidi_session):
    """Returns a helper that resolves a CSS system color keyword in a given
    browsing context."""

    async def _get_system_color(context, keyword):
        result = await bidi_session.script.call_function(
            function_declaration="""(keyword) => {
                const el = document.createElement("div");
                el.style.color = keyword;
                document.documentElement.appendChild(el);
                const color = getComputedStyle(el).color;
                el.remove();
                return color;
            }""",
            arguments=[{"type": "string", "value": keyword}],
            target=ContextTarget(context["context"]),
            await_promise=False,
        )
        return result["value"]

    return _get_system_color


@pytest_asyncio.fixture
async def get_forced_colors_state(bidi_session, get_system_color):
    """Returns a helper that captures the forced colors related state of a
    given browsing context: the `forced-colors` and `prefers-color-scheme`
    media features, and a system color that is adjusted by the forced colors
    palette."""

    async def _get_forced_colors_state(context):
        result = await bidi_session.script.call_function(
            function_declaration="""() => [
                matchMedia("(forced-colors: active)").matches,
                matchMedia("(prefers-color-scheme: dark)").matches,
            ]""",
            target=ContextTarget(context["context"]),
            await_promise=False,
        )
        forced_colors, prefers_dark = [
            item["value"] for item in result["value"]
        ]
        return {
            "forcedColors": forced_colors,
            "prefersDark": prefers_dark,
            "GrayText": await get_system_color(context, "GrayText"),
        }

    return _get_forced_colors_state


@pytest.fixture
def expected_forced_colors_state():
    """Returns a helper that computes the forced colors state that is expected
    when emulating the given theme."""

    def _expected_forced_colors_state(theme):
        return {
            "forcedColors": True,
            "prefersDark": theme == "dark",
            "GrayText": FORCED_COLORS_PALETTES[theme]["GrayText"],
        }

    return _expected_forced_colors_state


@pytest_asyncio.fixture
async def wait_for_forced_colors_state(
    bidi_session, configuration, get_forced_colors_state
):
    """Returns a helper that waits for the forced colors state of a given
    browsing context to match the expected state.

    The `prefers-color-scheme` of an iframe document is derived from the used
    color scheme of its embedding element, which is resolved during the
    rendering update of the parent document. For iframes this may therefore
    only be reflected asynchronously, e.g. when the parent document lives in
    a different process."""

    async def _wait_for_forced_colors_state(context, expected, timeout=2):
        async def check_state(_):
            assert await get_forced_colors_state(context) == expected

        wait = AsyncPoll(
            bidi_session, timeout=timeout * configuration["timeout_multiplier"]
        )
        await wait.until(check_state)

    return _wait_for_forced_colors_state


@pytest_asyncio.fixture
async def default_forced_colors_state(get_forced_colors_state, top_context):
    return await get_forced_colors_state(top_context)


@pytest_asyncio.fixture(autouse=True)
async def reset_forced_colors_mode_theme_override(bidi_session, top_context):
    """Clears any forced colors mode theme override that a test may have left
    behind, so that it does not leak into subsequent tests which share the
    session. Custom user contexts and new tabs are removed by their own
    fixtures, so only the global, default user context and top_context scopes
    need to be reset."""
    yield

    await bidi_session.emulation.set_forced_colors_mode_theme_override(
        theme=None,
    )
    await bidi_session.emulation.set_forced_colors_mode_theme_override(
        theme=None,
        user_contexts=["default"],
    )
    await bidi_session.emulation.set_forced_colors_mode_theme_override(
        theme=None,
        contexts=[top_context["context"]],
    )


@pytest.fixture(
    params=["default", "new"],
    ids=["Default user context", "Custom user context"],
)
def target_user_context(request):
    return request.param


@pytest_asyncio.fixture
async def affected_user_context(target_user_context, create_user_context):
    if target_user_context == "default":
        return "default"
    return await create_user_context()


@pytest_asyncio.fixture
async def not_affected_user_context(target_user_context, create_user_context):
    if target_user_context == "new":
        return "default"
    return await create_user_context()
