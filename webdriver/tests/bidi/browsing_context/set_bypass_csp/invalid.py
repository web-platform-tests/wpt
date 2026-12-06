import pytest

import webdriver.bidi.error as error

from . import send_bypass_csp, set_bypass_csp

pytestmark = pytest.mark.asyncio


async def test_params_bypass_missing(bidi_session):
    with pytest.raises(error.InvalidArgumentException):
        await send_bypass_csp(bidi_session, {})


@pytest.mark.parametrize("value", [False, 42, "true", {}, []])
async def test_params_bypass_invalid_type(bidi_session, value):
    with pytest.raises(error.InvalidArgumentException):
        await set_bypass_csp(bidi_session, value)


@pytest.mark.parametrize("value", [False, 42, "foo", {}])
async def test_params_contexts_invalid_type(bidi_session, value):
    with pytest.raises(error.InvalidArgumentException):
        await set_bypass_csp(bidi_session, True, contexts=value)


async def test_params_contexts_empty_list(bidi_session):
    with pytest.raises(error.InvalidArgumentException):
        await set_bypass_csp(bidi_session, True, contexts=[])


@pytest.mark.parametrize("value", [None, False, 42, {}, []])
async def test_params_contexts_entry_invalid_type(bidi_session, value):
    with pytest.raises(error.InvalidArgumentException):
        await set_bypass_csp(bidi_session, True, contexts=[value])


async def test_params_contexts_entry_invalid_value(bidi_session):
    with pytest.raises(error.NoSuchFrameException):
        await set_bypass_csp(bidi_session, True, contexts=["_invalid_"])


async def test_params_contexts_iframe(bidi_session, new_tab, get_test_page):
    url = get_test_page(as_frame=True)
    await bidi_session.browsing_context.navigate(
        context=new_tab["context"], url=url, wait="complete"
    )

    contexts = await bidi_session.browsing_context.get_tree(root=new_tab["context"])
    assert len(contexts[0]["children"]) == 1
    frame_context = contexts[0]["children"][0]["context"]

    with pytest.raises(error.InvalidArgumentException):
        await set_bypass_csp(bidi_session, True, contexts=[frame_context])


@pytest.mark.parametrize("value", [False, 42, "foo", {}])
async def test_params_user_contexts_invalid_type(bidi_session, value):
    with pytest.raises(error.InvalidArgumentException):
        await set_bypass_csp(bidi_session, True, userContexts=value)


async def test_params_user_contexts_empty_list(bidi_session):
    with pytest.raises(error.InvalidArgumentException):
        await set_bypass_csp(bidi_session, True, userContexts=[])


@pytest.mark.parametrize("value", [None, False, 42, {}, []])
async def test_params_user_contexts_entry_invalid_type(bidi_session, value):
    with pytest.raises(error.InvalidArgumentException):
        await set_bypass_csp(bidi_session, True, userContexts=[value])


async def test_params_user_contexts_entry_invalid_value(bidi_session):
    with pytest.raises(error.NoSuchUserContextException):
        await set_bypass_csp(bidi_session, True, userContexts=["_invalid_"])


async def test_params_contexts_and_user_contexts(bidi_session, top_context):
    with pytest.raises(error.InvalidArgumentException):
        await set_bypass_csp(
            bidi_session,
            True,
            contexts=[top_context["context"]],
            userContexts=["default"],
        )
