# Testing: https://w3c.github.io/core-aam/#ariaOwns
# See: https://w3c.github.io/aria/#aria-owns

TEST_HTML = """
<div role='group' id='owner' aria-owns='host_b host_a'></div>

<fancy-owned id='host_a'>
  <template shadowrootmode='closed' shadowrootreferencetarget='actual_owned_a'>
    <div role='group' id='actual_owned_a'>owned A</div>
  </template>
</fancy-owned>

<fancy-owned id='host_b'>
  <template shadowrootmode='closed' shadowrootreferencetarget='actual_owned_b'>
    <div role='group' id='actual_owned_b'>owned B</div>
  </template>
</fancy-owned>
"""


def test_atspi(atspi, session, inline):
    session.url = inline(TEST_HTML)

    owner = atspi.find_node("owner", session.url)
    actual_owned_nodes = [
        atspi.find_node("actual_owned_b", session.url),
        atspi.find_node("actual_owned_a", session.url),
    ]
    actual_owned_ids = ["actual_owned_b", "actual_owned_a"]

    # Spec:
    # User agents MAY expose the elements that are referenced by this property as children of the current element.
    # If the accessibility tree is not modified, expose as:
    # Relation: RELATION_NODE_PARENT_OF: points to accessible nodes matching IDREFs, if the referenced objects are in the accessibility tree.
    # Reverse Relation: RELATION_NODE_CHILD_OF: points to element.
    #
    # NOTE: currently fails in Chrome; it exposes the hosts instead of the
    # resolved reference targets as the owner's accessible children.
    owner_relations = atspi.get_relations_dictionary_helper(owner)
    if "RELATION_NODE_PARENT_OF" in owner_relations:
        assert owner_relations["RELATION_NODE_PARENT_OF"] == actual_owned_ids
        for actual_owned in actual_owned_nodes:
            owned_relations = atspi.get_relations_dictionary_helper(actual_owned)
            assert "RELATION_NODE_CHILD_OF" in owned_relations
            assert owned_relations["RELATION_NODE_CHILD_OF"] == ["owner"]
    else:
        owner_children_ids = []
        for i in range(atspi.Accessible.get_child_count(owner)):
            child = atspi.Accessible.get_child_at_index(owner, i)
            child_id = atspi.get_dom_id(child)
            owner_children_ids.append(child_id)

        # Spec (wai-aria/#aria-owns):
        # If an element has both aria-owns and DOM children then the order of the
        # accessibility children with respect to the parent/child relationship
        # is the DOM children first, then the elements referenced in aria-owns.
        assert owner_children_ids == actual_owned_ids

        for actual_owned in actual_owned_nodes:
            parent = atspi.Accessible.get_parent(actual_owned)
            assert parent is not None
            parent_id = atspi.get_dom_id(parent)
            assert parent_id == "owner"


# def test_axapi(axapi, session, inline):
#     session.url = inline(TEST_HTML)
#
#     # Spec:
#     # Property: AXOwns: pointers to accessible nodes matching IDREFs

# def test_ia2(ia2, session, inline):
#     session.url = inline(TEST_HTML)
#
#     # Spec:
#     # User agents MAY expose the elements that are referenced by this property as children of the current element.
#     # If the accessibility tree is not modified, expose as:
#     # Relation: IA2_RELATION_NODE_PARENT_OF: points to accessible nodes matching
#     # IDREFs, if the referenced objects are in the accessibility tree.
#     # Reverse Relation: IA2_RELATION_NODE_CHILD_OF: points to element.

# def test_uia(uia, session, inline):
#     session.url = inline(TEST_HTML)
#
#     # Spec:
#     # Expose the elements that are referenced by this property as children of the current element.
