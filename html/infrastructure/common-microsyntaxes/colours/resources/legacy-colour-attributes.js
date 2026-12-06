const value = "chucknorris";
const expected = "rgb(192, 0, 0)";
const borderColors = ["border-top-color", "border-right-color", "border-bottom-color", "border-left-color"];
const cases = [
  ["font", "color", ["color"]],
  ["marquee", "bgcolor", ["background-color"]],
  ...["table", "thead", "tbody", "tfoot", "tr", "td", "th"].map(e => [e, "bgcolor", ["background-color"]]),
  ["table", "bordercolor", borderColors],
  ["body", "bgcolor", ["background-color"]],
  ["body", "text", ["color"]],
];

for (const [localName, attribute, properties] of cases) {
  test(t => {
    let element;
    if (localName === "body") {
      element = document.body;
    } else {
      element = document.createElement(localName);
      document.body.append(element);
      t.add_cleanup(() => element.remove());
    }
    element.setAttribute(attribute, value);
    t.add_cleanup(() => element.removeAttribute(attribute));
    const style = getComputedStyle(element);
    for (const property of properties) {
      assert_equals(style.getPropertyValue(property), expected, property);
    }
  }, `<${localName} ${attribute}=${value}>`);
}
