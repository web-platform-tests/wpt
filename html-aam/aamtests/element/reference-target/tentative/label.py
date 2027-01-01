import pytest

# Testing: https://w3c.github.io/aria/html-aam/#el-label
# See: https://w3c.github.io/aria/html-aam/#att-for-label

CHILD_ELEMENT_HTML = """
<label id='target'>
    test label
    <fancy-input id='host'>
        <template shadowrootmode='closed' shadowrootreferencetarget='actual_input'>
            <input id='actual_input'>
        </template>
    </fancy-input>
</label>
"""

FOR_ATTRIBUTE_HTML = """
<label id='target' for='host'>
    test label
</label>
<fancy-input id='host'>
    <template shadowrootmode='closed' shadowrootreferencetarget='actual_input'>
        <input id='actual_input'>
    </template>
</fancy-input>
"""

TEST_HTML = {
    "child_element": CHILD_ELEMENT_HTML,
    "for_attribute": FOR_ATTRIBUTE_HTML,
}


@pytest.mark.parametrize("variant", TEST_HTML.keys())
def test_atspi(atspi, session, inline, variant):
    session.url = inline(TEST_HTML[variant])

    # Spec (#el-label, #att-for-label):
    # Role: ATK_ROLE_LABEL
    # Relations: ATK_RELATION_LABEL_FOR for a child labelable element or labelable element referred by for attribute. Note, related labelable element provides ATK_RELATION_LABELLED_BY pointing to the label.


    label = atspi.find_node("target", session.url)
    assert atspi.Accessible.get_role(label) == atspi.Role.LABEL
    relations = atspi.get_relations_dictionary_helper(label)
    assert "RELATION_LABEL_FOR" in relations
    assert relations["RELATION_LABEL_FOR"] == ["actual_input"]

    actual_input = atspi.find_node("actual_input", session.url)
    assert atspi.Accessible.get_name(actual_input) == "test label"
    reverse_relations = atspi.get_relations_dictionary_helper(actual_input)
    assert "RELATION_LABELLED_BY" in reverse_relations
    assert reverse_relations["RELATION_LABELLED_BY"] == ["target"]

# @pytest.mark.parametrize("variant", TEST_HTML.keys())
# def test_axapi(axapi, session, inline, variant):
#     session.url = inline(TEST_HTML[variant])
#
#     # Spec:
#     # AXRole: AXGroup
#     # AXSubrole: (nil)
#     # AXRoleDescription: "group"

# @pytest.mark.parametrize("variant", TEST_HTML.keys())
# def test_ia2(ia2, session, inline, variant):
#     session.url = inline(TEST_HTML[variant])
#
#     # Spec:
#     # Roles: ROLE_SYSTEM_STATICTEXT; IA2_ROLE_LABEL
#     # Relations: IA2_RELATION_LABEL_FOR with a labelable element that is child to the label or referred to by the label element's for attribute. The associated labelable element has IA2_RELATION_LABELLED_BY pointing to the label.

# @pytest.mark.parametrize("variant", TEST_HTML.keys())
# def test_uia(uia, session, inline, variant):
#     session.url = inline(TEST_HTML[variant])
#
#     # Spec:
#     # Control Type: Group
#     # Relations:
#     # When the label element contains a labelable element, the LabeledBy property for the element points to the UIA element for the label element.
#     # When the label element has a for attribute referencing a labelable element, the LabeledBy property for the referenced element points to the UIA element for the label element.
