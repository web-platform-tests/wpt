from urllib.parse import urlencode

from webdriver.bidi.modules.script import ContextTarget

# The policy blocks every script, so the inline script only runs when CSP is
# bypassed.
BLOCKING_POLICY = "script-src 'none'"

PAGE_SCRIPT = "<script>window.inlineScriptRan = true;</script>"

# A 1x1 transparent PNG.
PNG_DATA_URL = (
    "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAAC0lE"
    "QVR4nGNgAAIAAAUAAXpeqz8AAAAASUVORK5CYII="
)


def csp_page_url(url, policy=BLOCKING_POLICY, content=PAGE_SCRIPT, domain=""):
    """Return the URL of a page served with a Content-Security-Policy header.

    The headers.py handler splits each header on ":" and keeps only the first
    two parts, so the policy must not contain a colon (for example a URL
    source such as https://example.org).
    """
    assert ":" not in policy, "headers.py would truncate this policy"

    query = urlencode(
        [
            ("header", "Content-Type:text/html; charset=utf-8"),
            ("header", f"Content-Security-Policy:{policy}"),
            ("content", content),
        ]
    )
    return url(
        "/webdriver/tests/support/http_handlers/headers.py",
        query=query,
        domain=domain,
    )


def meta_csp_page_url(inline, policy=BLOCKING_POLICY):
    """Return the URL of a page whose policy comes from a meta element."""
    return inline(
        f"""<meta http-equiv="Content-Security-Policy" content="{policy}">
        {PAGE_SCRIPT}"""
    )


async def get_window_value(bidi_session, context, expression):
    result = await bidi_session.script.evaluate(
        expression=expression,
        target=ContextTarget(context["context"]),
        await_promise=False,
    )
    return result


async def inline_script_ran(bidi_session, context):
    result = await get_window_value(
        bidi_session, context, "window.inlineScriptRan === true"
    )
    return result["value"]


async def navigate(bidi_session, context, url):
    await bidi_session.browsing_context.navigate(
        context=context["context"], url=url, wait="complete"
    )


async def is_csp_bypassed(bidi_session, context, url):
    """Navigate to a page that blocks its inline script with CSP, and return
    whether the script ran."""
    await navigate(bidi_session, context, url)
    return await inline_script_ran(bidi_session, context)
