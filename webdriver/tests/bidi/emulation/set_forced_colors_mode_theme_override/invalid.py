import pytest

import webdriver.bidi.error as error
from tests.bidi import get_invalid_cases
from webdriver.bidi.undefined import UNDEFINED

from .conftest import SOME_THEME

pytestmark = pytest.mark.asyncio


@pytest.mark.parametrize("value", get_invalid_cases("list"))
async def test_params_contexts_invalid_type(bidi_session, value):
    with pytest.raises(error.InvalidArgumentException):
        await bidi_session.emulation.set_forced_colors_mode_theme_override(
            theme=SOME_THEME,
            contexts=value,
        )


async def test_params_contexts_empty_list(bidi_session):
    with pytest.raises(error.InvalidArgumentException):
        await bidi_session.emulation.set_forced_colors_mode_theme_override(
            theme=SOME_THEME,
            contexts=[],
        )


@pytest.mark.parametrize("value", get_invalid_cases("string"))
async def test_params_contexts_entry_invalid_type(bidi_session, value):
    with pytest.raises(error.InvalidArgumentException):
        await bidi_session.emulation.set_forced_colors_mode_theme_override(
            theme=SOME_THEME,
            contexts=[value],
        )


async def test_params_contexts_entry_invalid_value(bidi_session):
    with pytest.raises(error.NoSuchFrameException):
        await bidi_session.emulation.set_forced_colors_mode_theme_override(
            theme=SOME_THEME,
            contexts=["_invalid_context_id_"],
        )


async def test_params_contexts_iframe(
    bidi_session,
    new_tab,
    url,
    create_iframe,
):
    iframe = await create_iframe(new_tab, url("/"))

    with pytest.raises(error.InvalidArgumentException):
        await bidi_session.emulation.set_forced_colors_mode_theme_override(
            theme=SOME_THEME,
            contexts=[iframe["context"]],
        )


@pytest.mark.parametrize("value", get_invalid_cases("list"))
async def test_params_user_contexts_invalid_type(bidi_session, value):
    with pytest.raises(error.InvalidArgumentException):
        await bidi_session.emulation.set_forced_colors_mode_theme_override(
            theme=SOME_THEME,
            user_contexts=value,
        )


async def test_params_user_contexts_empty_list(bidi_session):
    with pytest.raises(error.InvalidArgumentException):
        await bidi_session.emulation.set_forced_colors_mode_theme_override(
            theme=SOME_THEME,
            user_contexts=[],
        )


@pytest.mark.parametrize("value", get_invalid_cases("string"))
async def test_params_user_contexts_entry_invalid_type(bidi_session, value):
    with pytest.raises(error.InvalidArgumentException):
        await bidi_session.emulation.set_forced_colors_mode_theme_override(
            theme=SOME_THEME,
            user_contexts=[value],
        )


async def test_params_user_contexts_entry_invalid_value(bidi_session):
    with pytest.raises(error.NoSuchUserContextException):
        await bidi_session.emulation.set_forced_colors_mode_theme_override(
            theme=SOME_THEME,
            user_contexts=["_invalid_user_context_id_"],
        )


async def test_params_contexts_and_user_contexts(bidi_session, top_context):
    with pytest.raises(error.InvalidArgumentException):
        await bidi_session.emulation.set_forced_colors_mode_theme_override(
            theme=SOME_THEME,
            contexts=[top_context["context"]],
            user_contexts=["default"],
        )


async def test_params_theme_missing(bidi_session, top_context):
    with pytest.raises(error.InvalidArgumentException):
        await bidi_session.emulation.set_forced_colors_mode_theme_override(
            theme=UNDEFINED,
            contexts=[top_context["context"]],
        )


@pytest.mark.parametrize("value", get_invalid_cases("string", nullable=True))
async def test_params_theme_invalid_type(bidi_session, top_context, value):
    with pytest.raises(error.InvalidArgumentException):
        await bidi_session.emulation.set_forced_colors_mode_theme_override(
            theme=value,
            contexts=[top_context["context"]],
        )


@pytest.mark.parametrize("value", ["", "none", "LIGHT", "Dark", "high-contrast"])
async def test_params_theme_invalid_value(bidi_session, top_context, value):
    with pytest.raises(error.InvalidArgumentException):
        await bidi_session.emulation.set_forced_colors_mode_theme_override(
            theme=value,
            contexts=[top_context["context"]],
        )
