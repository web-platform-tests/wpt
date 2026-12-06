from urllib.parse import urlencode

from webdriver.bidi.modules.script import ContextTarget

# The policy blocks every script, so the inline script only runs when CSP is
# bypassed.
BLOCKING_POLICY = "script-src 'none'"

PAGE_SCRIPT = "<script>window.inlineScriptRan = true;</script>"


def csp_page_url(url, policy=BLOCKING_POLICY, content=PAGE_SCRIPT, domain=""):
    """Return the URL of a page served with a Content-Security-Policy header."""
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
        {PAGE_SCRIPT}""",
        doctype="html_quirks",
    )


async def set_bypass_csp(bidi_session, bypass, **kwargs):
    params = {"bypass": bypass}
    params.update(kwargs)
    return await send_bypass_csp(bidi_session, params)


async def send_bypass_csp(bidi_session, params):
    future = await bidi_session.send_command("browsingContext.setBypassCSP", params)
    return await future


async def inline_script_ran(bidi_session, context):
    result = await bidi_session.script.evaluate(
        expression="window.inlineScriptRan === true",
        target=ContextTarget(context["context"]),
        await_promise=False,
    )
    return result["value"]


async def is_csp_bypassed(bidi_session, context, url):
    await bidi_session.browsing_context.navigate(
        context=context["context"], url=url, wait="complete"
    )
    return await inline_script_ran(bidi_session, context)
