# Testing: https://w3c.github.io/aria/html-aam/#att-command-dialogs
# See: https://w3c.github.io/aria/html-aam/#att-commandfor
# See: https://w3c.github.io/aria/html-aam/#el-dialog
# See: https://w3c.github.io/aria/core-aam/#ariaModalTrue

# The close button needs to be slotted inside the resolved dialog
# so that it is not inert while the dialog is open.
DIALOG_HTML = """
<fancy-dialog id='host'>
  <template shadowrootmode="open" shadowrootreferencetarget='actual_dialog'>
    <dialog id='actual_dialog'>
        content
        <slot></slot>
    </dialog>
  </template>
  <button id='close_invoker' command='close' commandfor='host'>close</button>
</fancy-dialog>
<button id='show_invoker' command='show-modal' commandfor='host'>show</button>
"""


def test_atspi(atspi, session, inline):
    session.url = inline(DIALOG_HTML)

    # The dialog starts closed, so both the dialog and the close button inside
    # it must be absent from the accessibility tree.
    atspi.assert_node_not_in_tree(session.url, "actual_dialog")
    atspi.assert_node_not_in_tree(session.url, "close_invoker")

    # Spec (#att-command-dialogs):
    # WAI-ARIA-1.2: A command attribute in the close and show-modal states provide no additional accessibility mappings to the button element.
    show_button = atspi.find_node("show_invoker", session.url)
    atspi.assert_no_aria_details_relation(show_button)
    assert atspi.get_attribute(show_button, "details-roles") is None
    atspi.assert_aria_expanded_undefined(show_button)

    # Clicking the show-modal invoker must open the resolved dialog.
    session.execute_script("show_invoker.click()")
    dialog_node = atspi.find_node("actual_dialog", session.url)
    # Spec (#el-dialog):
    # dialog role
    assert atspi.Accessible.get_role(dialog_node) == atspi.Role.DIALOG
    # Spec (core-aam/#ariaModalTrue):
    # State: STATE_MODAL
    assert "STATE_MODAL" in atspi.get_state_list_helper(dialog_node)

    # The modal dialog is open, so content outside it is inert and not
    # exposed in the accessibility tree.
    atspi.assert_node_not_in_tree(session.url, "show_invoker")

    # The slotted close button is inside the open modal dialog, so it
    # must be present in the accessibility tree.
    close_button = atspi.find_node("close_invoker", session.url)
    # Spec (#att-command-dialogs):
    # WAI-ARIA-1.2: A command attribute in the close and show-modal states provide no additional accessibility mappings to the button element.
    #
    # Note: We already asserted `show_button` is not present in
    # the accessibility tree so we can't test the absence of relations.
    atspi.assert_no_aria_details_relation(close_button)
    assert atspi.get_attribute(close_button, "details-roles") is None
    atspi.assert_aria_expanded_undefined(close_button)

    # Clicking the close invoker must close the resolved dialog.
    # Both the dialog and the close button must be absent from the
    # accessibility tree again.
    session.execute_script("close_invoker.click()")
    atspi.assert_node_not_in_tree(session.url, "actual_dialog")
    atspi.assert_node_not_in_tree(session.url, "close_invoker")
    # The show button must be present again, but still with no
    # relations or states mapped.
    show_button = atspi.find_node("show_invoker", session.url)
    atspi.assert_no_aria_details_relation(show_button)
    assert atspi.get_attribute(show_button, "details-roles") is None
    atspi.assert_aria_expanded_undefined(show_button)


# def test_axapi(axapi, session, inline):
#     session.url = inline(DIALOG_HTML)
#
#     # Spec:
#     # Not mapped

# def test_ia2(ia2, session, inline):
#     session.url = inline(DIALOG_HTML)
#
#     # Spec:
#     # Not mapped

# def test_uia(uia, session, inline):
#     session.url = inline(DIALOG_HTML)
#
#     # Spec:
#     # Not mapped
