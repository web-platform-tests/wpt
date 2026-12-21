# Testing: https://w3c.github.io/core-aam/#ariaDetails

TEST_HTML = """
<div role='group' id='test' aria-details='details'>content</div>

<fancy-details id='details'>
  <template shadowrootmode="closed"
            shadowrootreferencetarget='actual_details'>
    <div id='actual_details'>hello world</div>
  </template>
</fancy-details>
"""

def test_atspi(atspi, session, inline):
    session.url = inline(TEST_HTML)

    node = atspi.find_node("test", session.url)
    details_node = atspi.find_node("actual_details", session.url)
    atspi.assert_aria_details_relations([node], details_node)

# Intentionally no AX API test. AX API does not surface this node or attribute.

# def test_ia2(ia2, session, inline):
#     session.url = inline(TEST_HTML)
#
#     # Spec:
#     # Relation: IA2_RELATION_DETAILS: points to accessible nodes matching IDREFs, if the referenced objects are in the accessibility tree
#     # Reverse Relation: IA2_RELATION_DETAILS_FOR: points to element
#     # See also: Mapping Additional Relations

# def test_uia(uia, session, inline):
#     session.url = inline(TEST_HTML)
#
#     # Spec:
#     # Property: DescribedBy: points to accessible nodes matching IDREFs, if the referenced objects are in the accessibility tree
