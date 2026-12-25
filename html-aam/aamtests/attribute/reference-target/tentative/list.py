# Testing: https://w3c.github.io/aria/html-aam/#att-list
# See: https://w3c.github.io/aria/html-aam/#el-input-textetc-autocomplete
# See: https://w3c.github.io/aria/html-aam/#el-datalist
# See: https://w3c.github.io/aria/core-aam/#role-map-combobox
# See: https://w3c.github.io/aria/core-aam/#ariaControls

TEST_HTML = """
<input id='input' type='text' list='host'>
<fancy-datalist id='host'>
  <template shadowrootmode="open" shadowrootreferencetarget='actual_datalist'>
    <datalist id='actual_datalist'>
      <option value='one'></option>
      <option value='two'></option>
    </datalist>
  </template>
</fancy-datalist>
"""

def test_atspi(atspi, session, inline):
    session.url = inline(TEST_HTML)

    input = atspi.find_node("input", session.url)

    # Spec (#el-input-textetc-autocomplete):
    # combobox role, with the aria-controls property set to the same value as the list attribute.
    #
    # NOTE: the `input` can only have the combobox role if the reference
    # target was resolved correctly to `actual_datalist`.
    assert atspi.Accessible.get_role(input) == atspi.Role.COMBO_BOX
    # Spec:
    # Relations: ATK_RELATION_CONTROLLER_FOR point to the datalist element referred to by the IDREF value of the list attribute.
    #
    # NOTE: These are commented because it is unclear which node is the target
    # of the relation (See https://github.com/w3c/html-aam/issues/622).
    # Currently Chrome doesn't expose the relation anyway, even
    # in the non-reference-target case.
    # relations = atspi.get_relations_dictionary_helper(input)
    # assert 'RELATION_CONTROLLER_FOR' in relations
    # assert relations['RELATION_CONTROLLER_FOR'] == ['actual_datalist']

    # Spec (core-aam/#role-map-combobox):
    # Role: ROLE_COMBO_BOX
    # State: STATE_EXPANDABLE
    # State: STATE_HAS_POPUP
    #
    # NOTE: currently fails in Chrome which exposes STATE_HAS_POPUP but
    # not STATE_EXPANDABLE.
    states = atspi.get_state_list_helper(input)
    assert "STATE_EXPANDABLE" in states
    assert "STATE_HAS_POPUP" in states

    # Spec (#el-datalist):
    # listbox role, with the aria-multiselectable property set to "true" if the datalist's selection model allows multiple option elements to be selected at a time, and "false" otherwise.
    # Use WAI-ARIA mapping
    # Comments: If datalist is not linked to a proper input element, then datalist element is not mapped to accessibility APIs.
    #
    # NOTE: These are commented because it is unclear how the `datalist`
    # needs to be mapped (See https://github.com/w3c/html-aam/issues/622).
    # datalist = atspi.find_node("actual_datalist", session.url)
    # assert atspi.Accessible.get_role(datalist) == atspi.Role.LIST_BOX
    # assert atspi.Accessible.get_selection_iface(datalist) is not None


# def test_axapi(axapi, session, inline):
#     session.url = inline(TEST_HTML)
#
#     # Spec (#el-input-textetc-autocomplete, #att-list):
#     # AXRole: AXComboBox
#     # Property: AXLinkedUIElements: point to the datalist element referred to by the IDREF value of the list attribute.

# def test_ia2(ia2, session, inline):
#     session.url = inline(TEST_HTML)
#
#     # Spec (core-aam/#role-map-combobox, #att-list):
#     # Role: ROLE_SYSTEM_COMBOBOX State: STATE_SYSTEM_HASPOPUP State: STATE_SYSTEM_COLLAPSED if aria-expanded is not "true"
#     # IA2_RELATION_CONTROLLER_FOR point to the datalist element referred to by the IDREF value of the list attribute.

# def test_uia(uia, session, inline):
#     session.url = inline(TEST_HTML)
#
#     # Spec (core-aam/#role-map-combobox, #att-list):
#     # Control Type: ComboBox
#     # ControllerFor point to the datalist element referred to by the IDREF value of the list attribute.
