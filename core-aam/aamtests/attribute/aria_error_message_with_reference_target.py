# Testing: https://w3c.github.io/core-aam/#ariaErrorMessage

TEST_HTML = """
<div role='checkbox' id='test' aria-errormessage='error' aria-invalid='true'>content</div>
<fancy-error id='error'>
  <template shadowrootmode="closed"
            shadowrootreferencetarget='actual_error'>
    <div id='actual_error'>hello world</div>
  </template>
</fancy-error>
"""

def test_atspi(atspi, session, inline):
    session.url = inline(TEST_HTML)

    # Spec:
    # Relation: RELATION_ERROR_MESSAGE: points to accessible nodes matching IDREFs, if the referenced objects are in the accessibility tree
    # Reverse Relation: RELATION_ERROR_FOR: points to element

    node = atspi.find_node("test", session.url)
    relations = atspi.get_relations_dictionary_helper(node)
    assert 'RELATION_ERROR_MESSAGE' in relations
    assert relations['RELATION_ERROR_MESSAGE'] == ['actual_error']
    reverse_node = atspi.find_node('actual_error', session.url)
    reverse_relations = atspi.get_relations_dictionary_helper(reverse_node)
    assert 'RELATION_ERROR_FOR' in reverse_relations
    assert reverse_relations['RELATION_ERROR_FOR'] == ['test']

# def test_axapi(axapi, session, inline):
#     session.url = inline(TEST_HTML)
#
#     # Spec:
#     # Property: AXErrorMessageElements: pointers to accessible nodes matching IDREFs

# def test_ia2(ia2, session, inline):
#     session.url = inline(TEST_HTML)
#
#     # Spec:
#     # Relation: IA2_RELATION_ERROR: points to accessible nodes matching IDREFs, if the referenced objects are in the accessibility tree
#     # Reverse Relation: IA2_RELATION_ERROR_FOR: points to element
#     # See also: Mapping Additional Relations

# def test_uia(uia, session, inline):
#     session.url = inline(TEST_HTML)
#
#     # Spec:
#     # Property: ControllerFor: pointer to the target accessible object
