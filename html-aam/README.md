# HTML-AAM tests

Tests for [HTML Accessibility API Mappings](https://w3c.github.io/html-aam/).

## Layout

Folders follow the sections of the spec, and each test file covers one element (or one
element entry, where the spec splits an element by context):

| Folder | Spec section |
|---|---|
| `minimum-role/` | [3.4 Exposing HTML Features That Require a Minimum Role](https://w3c.github.io/html-aam/#minimum-role) |
| `element-role-mappings/` | [3.5 HTML Element Role Mappings](https://w3c.github.io/html-aam/#html-element-role-mappings) |
| `accname-computation-by-element/` | [4.1 Accessible Name Computations By HTML Element](https://w3c.github.io/html-aam/#accname-computation) |
| `aamtests/` | Platform accessibility API tests (ATSPI, AX API, IA2, UIA), one file per spec entry |
| `heading/` | Invalidly nested `h1`-`h6` (role and name), the native equivalent of `/wai-aria/heading/` |

## Naming test files

- Name the file after the element, the same way in every folder: `aside.html`,
  `input-email.html` (for `input type="email"`), `h1-h6.html`.
- In `element-role-mappings/`, where the spec has an entry per context, name the file after
  the entry's anchor without the `el-` prefix: `#el-aside-ancestorbodymain` is tested in
  `element-role-mappings/aside-ancestorbodymain.html`.
- Link the file to the spec with `<link rel="help" href="https://w3c.github.io/html-aam/#…">`:
  the element's role mapping entry in `element-role-mappings/`, the 4.1 subsection that covers
  the element in `accname-computation-by-element/`, and `#minimum-role` plus the element's
  entry in `minimum-role/`. This link is how consumers map test results back to the spec.
- Put every case for that element in the file as a subtest, e.g. `aside` in `article`, `nav`
  and `section`, with and without a name.
- Put cases that depend on an open spec issue in a sibling `.tentative.html` file, e.g.
  `img.tentative.html` next to `img.html`.
- If a case needs its own file (different setup, or it must not share a page with other
  tests), name it `<entry>-<detail>.html` and give it the same `rel=help` link, e.g.
  `input-checkbox-switch-dynamic.html`.
- The matching platform test lives in `aamtests/element/`, with the same name in
  underscores (`aside_ancestorbodymain.py`).

## Element role mappings without a computed role test

Not mapped (no role to test): `base`, `br`, `head`, `input type="hidden"`, `link`, `map`,
`meta`, `noscript`, `object`, `param`, `script`, `slot`, `source`, `style`, `template`,
`title`, `track`, `wbr`.

Blocked by [HTML-AAM issue #467](https://github.com/w3c/html-aam/issues/467):
`input type="number"` (`el-input-number`), `select` as a drop-down box (`el-select-combobox`).
These were the tests, commented out, before the files were split:

```html
<input type="number" data-testname="el-input-number" data-expectedrole="spinbutton" class="ex">
<select data-testname="el-select-combobox" data-expectedrole="combobox" class="ex"><option>a1</option><option>a2</option></select>
```

To do: `abbr`, `audio`, autonomous custom element, `body`, `canvas`, `cite`, `col`,
`colgroup`, `datalist`, `dialog` (modal), `dl`, `embed`, `figcaption`, form-associated custom
element, `html`, `iframe`, `input` (`color`, `date`, `datetime-local`, `file`, `image`,
`month`, `password`, `time`, `week`, and text-like types with a suggestions source element),
`kbd`, `label`, `legend`, `math`, `picture`, `rp`, `rt`, `ruby`, `svg` (see `/graphics-aam`
and `/svg-aam`), `td` and `th` in a grid (`el-td-gridcell`, `el-th-gridcell`), `th` as a plain
cell (`el-th`), `var`, `video`.
