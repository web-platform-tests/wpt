import pytest

# Testing: https://github.com/w3c/aria/pull/2617
# See: https://github.com/whatwg/html/pull/11006
# See: https://w3c.github.io/aria/core-aam/#ariaDescribedBy
# See: https://w3c.github.io/aria/core-aam/#ariaDetails
# See: https://w3c.github.io/aria/core-aam/#ariaExpandedTrue
# See: https://w3c.github.io/aria/core-aam/#ariaExpandedFalse
# See: https://w3c.github.io/aria/core-aam/#ariaHiddenTrue
# See: https://w3c.github.io/aria/core-aam/#role-map-tooltip
# See: https://w3c.github.io/aria/core-aam/#event-aria-expanded

PLAIN_HTML = """
<style>[interestfor] { interest-delay: 0s; }</style>
<button id='empty_invoker' interestfor='host'></button>
<button id='named_invoker' interestfor='host'>named invoker</button>
<fancy-hint id='host'>
  <template shadowrootmode="open" shadowrootreferencetarget='actual_popover'>
    <div id='actual_popover' popover>plain hint</div>
  </template>
</fancy-hint>
"""

@pytest.mark.parametrize(
    "dom_id,expected_name,expected_description",
    [
        ("empty_invoker", "plain hint", ""),
        ("named_invoker", "named invoker", "plain hint"),
    ],
)
def test_atspi_plain(atspi, session, inline, dom_id, expected_name, expected_description):
    session.url = inline(PLAIN_HTML)

    invoker = atspi.find_node(dom_id, session.url)

    # Spec:
    # A popover is "plain" if it contains only elements with a computed role of generic, text and images.

    # The popover starts hidden, so ensure it is absent from the
    # accessibility tree before hovering.
    atspi.assert_node_not_in_tree(session.url, "actual_popover")

    # Spec:
    # If no other accessible name is available, use the popover's inner
    # text for the accessible name. If the popover is not used as the
    # name, then use it to compute the accessible description.
    assert atspi.Accessible.get_name(invoker) == expected_name
    assert atspi.Accessible.get_description(invoker) == expected_description

    def hover():
        invoker_element = session.find.css(f"#{dom_id}", all=False)
        session.actions.sequence(
            "pointer", "pointer_id", {"pointerType": "mouse"}
        ).pointer_move(0, 0, origin=invoker_element).perform()

    # Hovering must show the popover designated by the reference target.
    hover()
    assert session.execute_script(
        "return document.getElementById('host').shadowRoot"
        ".getElementById('actual_popover').matches(':popover-open')"
    )

    # Spec:
    # If the interestfor-associated element is a "plain" popover:
    # - Set aria-hidden="true" on the target popover.
    #
    # Spec (core-aam/#ariaHiddenTrue):
    # Element SHOULD NOT be exposed.
    atspi.assert_node_not_in_tree(session.url, "actual_popover")

    # The name/description mappings must remain unchanged while the
    # popover is displayed.
    assert atspi.Accessible.get_name(invoker) == expected_name
    assert atspi.Accessible.get_description(invoker) == expected_description


# The button inside the popover makes it "rich".
RICH_HTML = """
<style>[interestfor] { interest-delay: 0s; }</style>
<button id='invoker' interestfor='host'>rich invoker</button>
<fancy-hint id='host'>
  <template shadowrootmode="open" shadowrootreferencetarget='actual_popover'>
    <div id='actual_popover' popover>
        hint
        <button>rich</button>
    </div>
  </template>
</fancy-hint>
"""


def test_atspi_rich(atspi, session, inline):
    session.url = inline(RICH_HTML)

    invoker = atspi.find_node("invoker", session.url)

    # Spec:
    # A popover is "rich" if it is not "plain".

    # Spec:
    # If the interestfor-associated element is a "rich" popover and is hidden: aria-expanded=false.
    atspi.assert_aria_expanded_false(invoker)

    # The popover is hidden intially, so it is absent from the accessibility tree
    # and no relationships are exposed.
    atspi.assert_node_not_in_tree(session.url, "actual_popover")
    atspi.assert_no_aria_details_relation(invoker)
    assert atspi.get_attribute(invoker, "details-roles") is None

    def click_invoker():
        session.find.css("#invoker", all=False).click()

    # Spec (core-aam/#event-aria-expanded):
    # object:state-changed:expanded
    event = atspi.expect_event(
        "object:state-changed:expanded", dom_id="invoker",
        action=click_invoker,
    )
    assert event.detail1 == 1

    # Clicking the invoker must show the resolved popover.
    assert session.execute_script(
        "return document.getElementById('host').shadowRoot"
        ".getElementById('actual_popover').matches(':popover-open')"
    )

    # Spec:
    # If the interestfor-associated element is a "rich" popover and is displayed: aria-expanded=true.
    atspi.assert_aria_expanded_true(invoker)

    # Spec:
    # Set aria-details pointing to the target popover.
    target_popover = atspi.find_node("actual_popover", session.url)
    atspi.assert_aria_details_relations([invoker], target_popover)

    # Spec:
    # Object attributes: details-roles:popover
    attributes = atspi.Accessible.get_attributes(invoker)
    assert attributes.get("details-roles") == "popover"

    # Spec:
    # Set a minimum role of tooltip on the target popover.
    # Spec (core-aam/#role-map-tooltip):
    # Role: ROLE_TOOL_TIP
    #
    # NOTE: currently fails in Chrome; it exposes ROLE_PANEL instead.
    assert atspi.Accessible.get_role(target_popover) == atspi.Role.TOOL_TIP


# def test_axapi(axapi, session, inline):
#     session.url = inline(PLAIN_HTML)
#     # Spec: Use WAI-ARIA mapping

# def test_ia2(ia2, session, inline):
#     session.url = inline(PLAIN_HTML)
#     # Spec: Use WAI-ARIA mapping
#     # Spec: Object attributes: details-roles:popover

# def test_uia(uia, session, inline):
#     session.url = inline(PLAIN_HTML)
#     # Spec: Use WAI-ARIA mapping
