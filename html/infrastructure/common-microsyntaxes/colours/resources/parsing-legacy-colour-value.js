// [input, expected computed color or null for failure, description]
const cases = [
  ["", null, "empty string"],
  [" ", "rgb(0, 0, 0)", "single space"],
  ["\t\n\f\r ", "rgb(0, 0, 0)", "only ASCII whitespace"],
  [" red ", "rgb(255, 0, 0)", "leading and trailing spaces are stripped"],
  ["\t\n\f\rred\t\n\f\r", "rgb(255, 0, 0)", "leading and trailing ASCII whitespace is stripped"],
  ["\u00a0red", "rgb(0, 237, 0)", "U+00A0 is not stripped"],
  ["1  2", "rgb(16, 2, 0)", "internal whitespace is not compressed"],
  ["light blue", "rgb(0, 11, 224)", "named color with internal space"],
  ["transparent", null],
  ["TRANSPARENT", null],
  ["TrAnSpArEnT", null],
  [" transparent ", null, "transparent with surrounding whitespace"],
  ["tran\u017fparent", "rgb(0, 0, 224)", "transparent with U+017F lookalike is not transparent"],
  ["red", "rgb(255, 0, 0)"],
  ["RED", "rgb(255, 0, 0)"],
  ["LightGoldenRodYellow", "rgb(250, 250, 210)"],
  ["rebeccapurple", "rgb(102, 51, 153)"],
  ["\u212ahaki", "rgb(0, 160, 0)", "khaki with U+212A KELVIN SIGN is not a named color"],
  ["ButtonFace", "rgb(176, 0, 206)", "CSS2 system color is not recognized"],
  ["Window", "rgb(0, 13, 0)", "CSS2 system color is not recognized"],
  ["Canvas", "rgb(202, 0, 160)", "CSS system color is not recognized"],
  ["currentcolor", "rgb(192, 224, 0)", "currentcolor is not recognized"],
  ["inherit", "rgb(0, 224, 0)", "inherit is not recognized"],
  ["#abc", "rgb(170, 187, 204)"],
  ["#ABC", "rgb(170, 187, 204)"],
  ["#0f0", "rgb(0, 255, 0)"],
  ["abc", "rgb(10, 11, 12)", "three hex digits without #"],
  ["#a", "rgb(10, 0, 0)"],
  ["#ab", "rgb(10, 11, 0)"],
  ["#abcdef", "rgb(171, 205, 239)"],
  ["#ab\u00e7", "rgb(10, 11, 0)", "#rgb with non-ASCII non-hex character"],
  ["##abc", "rgb(10, 188, 0)", "only one # is removed"],
  ["\ud83d\ude00", "rgb(0, 0, 0)", "non-BMP character"],
  ["#\ud83d\ude00abc", "rgb(0, 171, 192)", "non-BMP character becomes 00"],
  ["0".repeat(128) + "fff", "rgb(0, 0, 0)", "truncated to 128 characters"],
  ["0".repeat(127) + "fff", "rgb(0, 0, 240)", "130 characters, truncated"],
  ["#" + "0".repeat(127) + "ff", "rgb(0, 0, 0)", "truncated to 128 characters before removing #"],
  ["\u{1F600}".repeat(64) + "fff", "rgb(0, 0, 0)", "non-BMP characters become 00 before truncation"],
  ["zzz", "rgb(0, 0, 0)", "non-hex characters become 0"],
  ["#zzz", "rgb(0, 0, 0)", "#rgb with non-hex characters"],
  ["chucknorris", "rgb(192, 0, 0)"],
  ["l33tsp34k", "rgb(3, 0, 52)"],
  ["crap", "rgb(192, 160, 0)"],
  ["ninjaturtle", "rgb(0, 160, 0)"],
  ["1", "rgb(1, 0, 0)", "padding"],
  ["12", "rgb(1, 2, 0)", "padding"],
  ["1234", "rgb(18, 52, 0)", "padding"],
  ["12345", "rgb(18, 52, 80)", "padding"],
  ["123456789", "rgb(18, 69, 120)", "three-digit components"],
  ["123456789abcdef012345678", "rgb(18, 154, 18)", "eight-digit components"],
  ["123456789abcdef0123456789abc", "rgb(52, 222, 120)", "only the last 8 characters of each component are kept"],
  ["001002004", "rgb(1, 2, 4)", "leading zeros removed"],
  ["000100020004", "rgb(1, 2, 4)", "leading zeros removed"],
  ["100002004", "rgb(16, 0, 0)", "leading zeros not removed when one component lacks them"],
  ["0000000f0000000f0000000f", "rgb(15, 15, 15)", "leading zeros removed down to two characters"],
  ["000f000f000f", "rgb(15, 15, 15)"],
  ["#aabbccdd", "rgb(170, 188, 221)", "#rrggbbaa is not CSS syntax"],
  ["#abcd", "rgb(171, 205, 0)", "#rgba is not CSS syntax"],
  ["rgb(1, 2, 3)", "rgb(0, 16, 0)", "rgb() function"],
  ["rgba(255, 0, 0, 0.5)", "rgb(0, 80, 0)", "rgba() function"],
  ["hsl(120, 100%, 50%)", "rgb(0, 1, 80)", "hsl() function"],
  ["aabbcc", "rgb(170, 187, 204)", "six hex digits without #"]
];

const sentinel = "rgb(1, 2, 3)";
const container = document.createElement("div");
container.style.color = sentinel;
document.body.append(container);

for (const [input, expected, description] of cases) {
  const name = input.length > 32 ? description :
    format_value(input) + (description ? ` (${description})` : "");
  test(t => {
    const font = document.createElement("font");
    font.setAttribute("color", input);
    container.append(font);
    t.add_cleanup(() => font.remove());
    assert_equals(getComputedStyle(font).color, expected ?? sentinel);
  }, name);
}
