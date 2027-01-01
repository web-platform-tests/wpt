# Testing: https://w3c.github.io/aria/html-aam/#att-headers
# See: https://whatpr.org/html/10995/tables.html
# See: https://html.spec.whatwg.org/multipage/tables.html#attr-tdth-headers

# The referenced `th` is placed in a different row and column
# than the `td` so the table spec's header inference algorithm
# cannot associate them and we can ensure the relations
# exist only because the IDREF resolved the reference target.
TEST_HTML = """
<table id='table'>
  <tr><td id='cell' headers='host'>D1</td><td>D2</td></tr>
  <tr id='headerRow'><td>D3</td></tr>
</table>
<script>
  customElements.define('fancy-th', class extends HTMLElement {
    constructor() {
      super();
      const shadow = this.attachShadow({mode: 'open', referenceTarget: 'actual_th'});

      // The th is created using `createElement` instead of `shadowRoot.innerHTML`
      // as the latter would strip the `th` due to table parsing rules;
      const th = document.createElement('th');
      th.id = 'actual_th';
      th.textContent = 'Header';

      shadow.appendChild(th);
    }
  });

  // Custom element inside a tr must be built programmatically since the
  // HTML parser foster-parents custom tags out of table row.
  const host = document.createElement('fancy-th');
  host.id = 'host';
  document.getElementById('headerRow').appendChild(host);
</script>
"""

# The resolved headers target is not a th element, so the association
# is invalid. The span is placed in a different row and column so that
# the header inference algorithm cannot associate them.
INVALID_TARGET_HTML = """
<table id='table'>
  <tr><td id='cell' headers='host'>D1</td><td>D2</td></tr>
  <tr id='headerRow'><td>D3</td></tr>
</table>
<script>
  customElements.define('fancy-content', class extends HTMLElement {
    constructor() {
      super();
      const shadow = this.attachShadow({mode: 'open', referenceTarget: 'actual_span'});
      const span = document.createElement('span');
      span.id = 'actual_span';
      span.textContent = 'Invalid Header';
      shadow.appendChild(span);
    }
  });

  // Custom element inside a tr must be built programmatically since the
  // HTML parser foster-parents custom tags out of table row.
  const host = document.createElement('fancy-content');
  host.id = 'host';
  document.getElementById('headerRow').appendChild(host);
</script>
"""


def test_atspi_baseline(atspi, session, inline):
    session.url = inline(TEST_HTML)

    # Spec (whatwg/html#10995):
    # The headers attribute, if specified, must be a valid unordered set of unique element references attribute such that each of the resolved headers target elements is a th element taking part in the same table as the td or th element.
    # If the principal cell has a headers attribute specified For each element of the principal cell's resolved headers target elements: if element is a cell in the same table and element is not the principal cell, then add element to header list.
    # Spec:
    # ATK: Links the cell to its row and column header cells (note, only one row and one column header cells can be exposed because of API restrictions). See atk_table_get_row_header and atk_table_get_column_header.
    #
    # NOTE: currently fails in Chrome
    cell = atspi.find_node("cell", session.url)
    headers = atspi.get_header_cell_ids(cell)
    # As quoted in the above spec comment, the header list is unordered and
    # there is no distinction between row and column headers.
    assert set(headers["row"] + headers["column"]) == {"actual_th"}


def test_atspi_invalid_target(atspi, session, inline):
    session.url = inline(INVALID_TARGET_HTML)

    # Spec (whatwg/html#10995):
    # The headers attribute, if specified, must be a valid unordered set of unique element references attribute such that each of the resolved headers target elements is a th element taking part in the same table as the td or th element.
    #
    # NOTE: The `headers` attribute resolves to a `span` and not a `th`, so
    # there must be no headers exposed.
    cell = atspi.find_node("cell", session.url)
    assert atspi.get_header_cell_ids(cell) == {"row": [], "column": []}

# def test_axapi(axapi, session, inline):
#     session.url = inline(TEST_HTML)
#
#     # Spec:
#     # Expose via AXColumnHeaderUIElements and AXRowHeaderUIElements

# def test_ia2(ia2, session, inline):
#     session.url = inline(TEST_HTML)
#
#     # Spec:
#     # Links the cell to its header cells. Exposed via IAccessibleTableCell::rowHeaderCells and IAccessibleTableCell::columnHeaderCells.

# def test_uia(uia, session, inline):
#     session.url = inline(TEST_HTML)
#
#     # Spec:
#     # Exposed via Table.ItemColumnHeaderItems and Table.ItemRowHeaderItems.
