# Testing: https://w3c.github.io/aria/html-aam/#att-popovertarget
# See: https://w3c.github.io/aria/core-aam/#ariaExpandedTrue
# See: https://w3c.github.io/aria/core-aam/#ariaExpandedFalse
# See: https://w3c.github.io/aria/core-aam/#ariaDetails
# See: https://w3c.github.io/aria/core-aam/#event-aria-expanded

TEST_HTML = """
<button id='invoker' popovertarget='host'>button</button>
<fancy-popover id='host'>
  <template shadowrootmode="open" shadowrootreferencetarget='actual_popover'>
    <div id='actual_popover' popover>content <button>inner</button></div>
  </template>
</fancy-popover>
"""

def test_atspi_baseline(atspi, session, inline):
    session.url = inline(TEST_HTML)

    # Spec:
    # Use WAI-ARIA mapping

    invoker = atspi.find_node("invoker", session.url)

    # Spec:
    # WAI-ARIA-1.2: If the associated element is hidden: aria-expanded=false
    atspi.assert_aria_expanded_false(invoker)

    def click_button():
        session.execute_script("invoker.click()")

    # Clicking the invoker must open the popover designated by the reference target.
    # Spec (core-aam/#event-aria-expanded):
    # object:state-changed:expanded
    event = atspi.expect_event(
        "object:state-changed:expanded", dom_id="invoker",
        action=click_button,
    )
    assert event.detail1 == 1

    # Spec:
    # WAI-ARIA-1.2: If the associated element is displayed as a popover: aria-expanded=true
    atspi.assert_aria_expanded_true(invoker)

    # Spec:
    # Comments: User Agents MUST expose an aria-details relation with the associated popover element.
    target_popover = atspi.find_node("actual_popover", session.url)
    atspi.assert_aria_details_relations([invoker], target_popover)

    # Spec:
    # Object attributes: details-roles:popover
    #
    # Note: like the details relation, this mapping is only
    # exposed while the popover is displayed.
    attributes = atspi.Accessible.get_attributes(invoker)
    assert attributes.get("details-roles") == "popover"


# The resolved popover is the next immediate accessibility sibling of the invoker.
SIBLING_HTML = """
<fancy-popover id='host'>
  <template shadowrootmode="open" shadowrootreferencetarget='actual_popover'>
    <slot></slot>
    <div id='actual_popover' popover>content <button>inner</button></div>
  </template>
  <button id='invoker' popovertarget='host'>button</button>
</fancy-popover>
"""


def test_atspi_sibling_exception(atspi, session, inline):
    session.url = inline(SIBLING_HTML)

    # Spec:
    # Comments: User Agents MUST expose an aria-details relation with the associated popover element except under the following conditions:
    #  - The associated popover element is the next immediate accessibility sibling to the invoking element.
    #  - ...

    invoker = atspi.find_node("invoker", session.url)
    assert "STATE_EXPANDED" not in atspi.get_state_list_helper(invoker)

    def click_button():
        session.execute_script("invoker.click()")

    # Clicking the invoker must still open the resolved popover; only the
    # details relation is suppressed by the sibling exception.
    event = atspi.expect_event(
        "object:state-changed:expanded", dom_id="invoker",
        action=click_button,
    )
    assert event.detail1 == 1
    assert "STATE_EXPANDED" in atspi.get_state_list_helper(invoker)

    # NOTE: currently fails in Chrome as it exposes the relation
    # even though the 'actual_popover' is the immediate accessibility
    # sibling of the button in Chrome's accessiblity tree.
    atspi.assert_no_aria_details_relation(invoker)
    assert atspi.get_attribute(invoker, "details-roles") is None


# The invoker is a DOM tree descendant of the host, but *not* an
# accessibility tree descendant of the resolved popover.
DESCENDANT_EXCEPTION_NEGATIVE_HTML = """
<fancy-popover id='host'>
  <template shadowrootmode="open" shadowrootreferencetarget='actual_popover'>
    <div><div id='actual_popover' popover>content</div></div>
    <slot></slot>
  </template>
  <button id='invoker' popovertarget='host'>button</button>
</fancy-popover>
"""


def test_atspi_descendant_exception_not_applied_after_reference_target_resolution(atspi, session, inline):
    session.url = inline(DESCENDANT_EXCEPTION_NEGATIVE_HTML)

    # Spec:
    # Comments: User Agents MUST expose an aria-details relation with the associated popover element except under the following conditions:
    #  - The element's implicit or explicit popovertargetaction is the "auto" state and the element is a descendant of the popover it is associated with.
    #  - ...
    #
    # Note: We check the exception must *not* apply here as the invoker is a
    # descendant of the host but not of the resolved popover.

    invoker = atspi.find_node("invoker", session.url)
    assert "STATE_EXPANDED" not in atspi.get_state_list_helper(invoker)

    def click_button():
        session.execute_script("invoker.click()")

    event = atspi.expect_event(
        "object:state-changed:expanded", dom_id="invoker",
        action=click_button,
    )
    assert event.detail1 == 1
    assert "STATE_EXPANDED" in atspi.get_state_list_helper(invoker)

    target_popover = atspi.find_node("actual_popover", session.url)
    atspi.assert_aria_details_relations([invoker], target_popover)


# The invoker is an accessiblity tree descendant of the resolved popover.
DESCENDANT_HTML = """
<fancy-popover id='host'>
  <template shadowrootmode="open" shadowrootreferencetarget='actual_popover'>
    <div id='actual_popover' popover>
      content
      <slot></slot>
    </div>
  </template>
  <button id='invoker' popovertarget='host'>close</button>
</fancy-popover>
"""


def test_atspi_descendant_exception(atspi, session, inline):
    session.url = inline(DESCENDANT_HTML)

    # Spec:
    # Comments: User Agents MUST expose an aria-details relation with the associated popover element except under the following conditions:
    #  - The element's implicit or explicit popovertargetaction is the "auto" state and the element is a descendant of the popover it is associated with.
    #  - ...
    # WAI-ARIA-1.2: If the associated element is an accessibility ancestor of the element with the command attribute or is not present in the DOM: aria-expanded=undefined.
    #
    # NOTE: currently fails in Chrome, which exposes the relation, the
    # details-roles attribute and the expanded states in this case.

    # Open the popover first as the invoker won't be present in the
    # accessibility tree otherwise.
    open_popover(atspi, session, "actual_popover")

    invoker = atspi.find_node("invoker", session.url)
    atspi.assert_aria_expanded_undefined(invoker)
    atspi.assert_no_aria_details_relation(invoker)
    assert atspi.get_attribute(invoker, "details-roles") is None

# The invoker's popovertarget action is 'hide'.
ACTION_HIDE_HTML = """
<button id='invoker' popovertarget='host' popovertargetaction='hide'>button</button>
<fancy-popover id='host'>
  <template shadowrootmode="open" shadowrootreferencetarget='actual_popover'>
    <div id='actual_popover' popover>content <button>inner</button></div>
  </template>
</fancy-popover>
"""


def test_atspi_action_hide_exception(atspi, session, inline):
    session.url = inline(ACTION_HIDE_HTML)

    # Spec:
    # Comments: User Agents MUST expose an aria-details relation with the associated popover element except under the following conditions:
    #  - The element's popovertargetaction attribute value is "hide".
    #  - ...

    # Open the popover with `showPopover()` since a click can't be used for
    # an invoker whose action is 'hide'.
    open_popover(atspi, session, "actual_popover")

    invoker = atspi.find_node("invoker", session.url)
    atspi.assert_no_aria_details_relation(invoker)
    assert atspi.get_attribute(invoker, "details-roles") is None

    # Spec:
    # WAI-ARIA-1.2: If the associated element is displayed as a popover: aria-expanded=true.
    # Note this row has no popovertargetaction-based exception.
    #
    # NOTE: currently fails in Chrome, which exposes STATE_EXPANDABLE
    # but not STATE_EXPANDED on the invoker while the popover is displayed.
    atspi.assert_aria_expanded_true(invoker)

# The host is a valid popover but its reference target is not.
INVALID_TARGET_HTML = """
<fancy-popover id='host' popover>
  <template shadowrootmode="open" shadowrootreferencetarget='invalid_popover'>
    <div id='invalid_popover'>content</div>
  </template>
</fancy-popover>
<button id='invoker' popovertarget='host'>button</button>
"""


def test_atspi_invalid_target(atspi, session, inline):
    session.url = inline(INVALID_TARGET_HTML)

    # Spec:
    # WAI-ARIA-1.2: If the associated element is not a valid popover element: no aria-expanded mapping.

    invoker = atspi.find_node("invoker", session.url)
    atspi.assert_aria_expanded_undefined(invoker)

    # NOTE: The spec does not explicitly require the details mapping to
    # be suppressed for an invalid target, but it makes sense to assert
    # its absence anyway, since there is no valid popover association
    # to expose.
    atspi.assert_no_aria_details_relation(invoker)
    assert atspi.get_attribute(invoker, "details-roles") is None


# The host is a valid popover but its reference target is not present in the DOM.
MISSING_TARGET_HTML = """
<fancy-popover id='host' popover>
  <template shadowrootmode="open" shadowrootreferencetarget='missing_popover'>
    <div id='actual_popover' popover>content</div>
  </template>
</fancy-popover>
<button id='invoker' popovertarget='host'>button</button>
"""


def test_atspi_missing_target(atspi, session, inline):
    session.url = inline(MISSING_TARGET_HTML)

    # Spec:
    # WAI-ARIA-1.2: If the associated element is an accessibility ancestor of the element with the command attribute or is not present in the DOM: aria-expanded=undefined.

    # The 'host' element exists, but its reference target is null, so
    # there is no associated element.
    invoker = atspi.find_node("invoker", session.url)
    atspi.assert_aria_expanded_undefined(invoker)
    atspi.assert_no_aria_details_relation(invoker)
    assert atspi.get_attribute(invoker, "details-roles") is None

# def test_axapi(axapi, session, inline):
#     session.url = inline(TEST_HTML)
#
#     # Spec:
#     # Use WAI-ARIA mapping

# def test_ia2(ia2, session, inline):
#     session.url = inline(TEST_HTML)
#
#     # Spec:
#     # Use WAI-ARIA mapping
#     # Object attributes: details-roles:popover

# def test_uia(uia, session, inline):
#     session.url = inline(TEST_HTML)
#
#     # Spec:
#     # Use WAI-ARIA mapping


def open_popover(api, session, popover_id):
    """Open the given popover programmatically via showPopover() and wait
    until it is shown at the DOM level."""
    import time

    session.execute_script(
        f"host.shadowRoot.getElementById('{popover_id}').showPopover()"
    )
    deadline = time.time() + api.timeout / 2
    while time.time() < deadline:
        opened = session.execute_script(
            f"return host.shadowRoot.getElementById('{popover_id}').matches(':popover-open')"
        )
        if opened:
            return
        time.sleep(0.1)
    raise AssertionError("popover did not open at the DOM level")

