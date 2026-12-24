import pytest

from tests.support.image import png_dimensions

from . import get_visual_viewport_dimensions

pytestmark = pytest.mark.asyncio


# Tentative: implementations are not required to support a fractional
# device pixel ratio. They can return "unsupported operation" for it.
async def test_capture_with_fractional_dpr(bidi_session, new_tab, inline):
    dpr = 0.5

    page = inline("<div style='background-color: black; width: 100px; height: 100px;'></div>")
    await bidi_session.browsing_context.navigate(
        context=new_tab["context"], url=page, wait="complete"
    )

    original_viewport = await get_visual_viewport_dimensions(bidi_session, new_tab)

    await bidi_session.browsing_context.set_viewport(
        context=new_tab["context"],
        device_pixel_ratio=dpr)

    data = await bidi_session.browsing_context.capture_screenshot(context=new_tab["context"])
    # Rounding of fractional physical pixels is implementation-defined.
    assert png_dimensions(data) == pytest.approx(
        (original_viewport["width"] * dpr, original_viewport["height"] * dpr), abs=1.0
    )
