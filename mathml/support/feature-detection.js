// This is a helper for MathML feature detection.
// It is indented to be used to prevent false negative test results.

function is_approx_equals(v1, v2) { return Math.abs(v1 - v2) < 1; }

function layout_as_mrow(element, optional_tweaks_before_measurement) {
  element.insertAdjacentHTML("beforeend", `\
<mspace height='40px' width='20px'></mspace>\
<mspace depth='60px' width='30px'></mspace>`);
  if (optional_tweaks_before_measurement)
    optional_tweaks_before_measurement();
  const mspaceBox1 = element.children[0].getBoundingClientRect();
  const mspaceBox2 = element.children[1].getBoundingClientRect();
  // We don't rely on element's box here, because of Mozilla bug 2018403 for
  // math and mtd elements.
  const has_expected_layout =
    is_approx_equals(mspaceBox2.right - mspaceBox1.left, 50) &&
    is_approx_equals(mspaceBox2.bottom - mspaceBox1.top, 100) &&
    is_approx_equals(mspaceBox1.right, mspaceBox2.left) &&
    is_approx_equals(mspaceBox1.bottom, mspaceBox2.top);
  element.children[1].remove();
  element.children[0].remove();
  return has_expected_layout;
}

function layout_as_mtext(math_container, token_tag_name) {
  // Most fonts will render capital O and Q similarly, the latter having a tail
  // extending below the bottom of the former. If normal text layout is used,
  // the bottom of their bounding boxes would still match. But MathML cares
  // about "ink" extent, so bottom of Q should be below the bottom of O.
  math_container.insertAdjacentHTML("beforeend", `<${token_tag_name} style="font-size: 100px; font-family: initial" mathvariant="normal">O</${token_tag_name}><${token_tag_name} style="font-size: 100px; font-family: initial" mathvariant="normal">Q</${token_tag_name}>`);
  const token_boxes = Array.from(math_container.getElementsByTagName(token_tag_name)).map(e => e.getBoundingClientRect());
  const middle_lines = token_boxes.map(box => box.bottom);
  const ink_extent_considered =
    !is_approx_equals(middle_lines[0], middle_lines[1]);
  math_container.children[1].remove();
  math_container.children[0].remove();
  return ink_extent_considered;
}

var MathMLFeatureDetection = {
    "has_a": function() {
      if (!this.hasOwnProperty("_has_a")) {
        document.body.insertAdjacentHTML("beforeend", "<math><a></a></math>");
        const math = document.body.lastElementChild;
        const a = math.firstElementChild;
        this._has_a = a.__proto__.constructor.name === "MathMLAnchorElement" &&
          layout_as_mrow(a);
        document.body.removeChild(math);
      }
      return this._has_a;
    },

    "has_annotation": function() {
        // FIXME: Improve feature detection.
        return this.has_mspace();
    },

    "has_annotation-xml": function() {
        // FIXME: Improve feature detection.
        return this.has_mspace();
    },

    "has_maction": function() {
      if (!this.hasOwnProperty("_has_maction")) {
        document.body.insertAdjacentHTML("beforeend", "<math display='block'><maction><mn>1</mn><mn>2</mn></maction></math>");
        const math = document.body.lastElementChild;
        const maction = math.firstElementChild;
        this._has_maction =
          window.getComputedStyle(maction.children[1]).display === "none";
        maction.children[1].remove();
        maction.children[0].remove();
        this._has_maction = this._has_maction &&
          layout_as_mrow(maction, () => {
            // Make sure the second child has a non-none display value, so it
            // takes part into the layout.
            maction.children[1].style.display =
              window.getComputedStyle(maction.children[0]).display;
          });
        document.body.removeChild(math);
      }
      return this._has_maction;
    },

    "has_math": function() {
      if (!this.hasOwnProperty("_has_math")) {
        document.body.insertAdjacentHTML("beforeend", "<math></math>");
        const math = document.body.lastElementChild;
        this._has_math = layout_as_mrow(math);
        document.body.removeChild(math);
      }
      return this._has_math;
    },

    "has_menclose": function() {
        // Just check whether <mrow> is supported because discussion on this is
        // still open ( https://github.com/mathml-refresh/mathml/issues/105 )
        // and it would have to behave at least like an mrow, even if it becomes
        // an unknown element at the end.
        return this.has_mrow();
    },

    "has_merror": function() {
      if (!this.hasOwnProperty("_has_merror")) {
        document.body.insertAdjacentHTML("beforeend",
                                         "<math><merror></merror></math>");
        const math = document.body.lastElementChild;
        const merror = math.firstElementChild;
        this._has_merror =
          window.getComputedStyle(merror).borderWidth === "1px";
        this._has_merror = this._has_merror &&
          layout_as_mrow(merror, () => {
            // Remove border around merror so that it does not affect metrics.
            merror.style.border = "0";
          });
        document.body.removeChild(math);
      }
      return this._has_merror;
    },

    "has_mfrac": function() {
        if (!this.hasOwnProperty("_has_mfrac")) {
            // Use tall enough fraction to avoid side effect of min num/denum shifts.
            document.body.insertAdjacentHTML("beforeend", "<math>\
<mfrac>\
  <mspace height='50px' depth='50px'></mspace>\
  <mspace height='50px' depth='50px'></mspace>\
</mfrac>\
<mfrac>\
  <mspace height='60px' depth='60px'></mspace>\
  <mspace height='60px' depth='60px'></mspace>\
</mfrac>\
</math>");
            var math = document.body.lastElementChild;
            var mfrac = math.getElementsByTagName("mfrac");
            // height/depth will add 40px per MathML, 20px if mfrac does not stack its children and none if mspace is not supported.
            this._has_mfrac =
                mfrac[1].getBoundingClientRect().height -
                mfrac[0].getBoundingClientRect().height > 30;
            document.body.removeChild(math);
        }
        return this._has_mfrac;
    },

    "has_mi": function() {
      if (!this.hasOwnProperty("_has_mi")) {
        // FIXME: Improve feature detection. For now we only check the mtext
        // layout. Automatic italic is a bit more difficult to test without
        // knowing the font used and we can't check text-transform: math-auto
        // because that is not enabled in Safari yet.
        document.body.insertAdjacentHTML("beforeend", "<math></math>");
        const math = document.body.lastElementChild;
        this._has_mi = layout_as_mtext(math, "mi");
        document.body.removeChild(math);
      }
      return this._has_mi;
    },

    "has_mmultiscripts": function() {
        if (!this.hasOwnProperty("_has_mmultiscripts")) {
          document.body.insertAdjacentHTML("beforeend", `
<math>
  <mmultiscripts style="font-size: 10px">
    <mspace width="10px" height="5px" depth="5px"></mspace>
    <mmultiscripts style="font-size: 10px">
      <mspace width="10px" height="5px" depth="5px"></mspace>
      <mmultiscripts style="font-size: 10px">
        <mspace width="10px" height="5px" depth="5px"></mspace>
        <mmultiscripts style="font-size: 10px">
          <mspace width="10px" height="5px" depth="5px"></mspace>
          <mspace width="10px" height="5px" depth="5px"></mspace>
          <mrow></mrow>
        </mmultiscripts>
        <mrow></mrow>
      </mmultiscripts>
      <mrow></mrow>
    </mmultiscripts>
    <mmultiscripts style="font-size: 10px">
      <mspace width="10px" height="5px" depth="5px"></mspace>
      <mrow></mrow>
      <mmultiscripts style="font-size: 10px">
        <mspace width="10px" height="5px" depth="5px"></mspace>
        <mrow></mrow>
        <mmultiscripts style="font-size: 10px">
          <mspace width="10px" height="5px" depth="5px"></mspace>
          <mrow></mrow>
          <mspace width="10px" height="5px" depth="5px"></mspace>
        </mmultiscripts>
      </mmultiscripts>
    </mmultiscripts>
  </mmultiscripts>
</math>`);
          let math = document.body.lastElementChild;
          let mscripts = math.firstElementChild;
          let mspaceBaseBox = mscripts.children[0].getBoundingClientRect();
          let mspacesSub = Array.from(mscripts.children[1].getElementsByTagName("mspace"));
          let mspacesSup = Array.from(mscripts.children[2].getElementsByTagName("mspace"));
          let mspaceBoxSub = mspacesSub.at(-1).getBoundingClientRect();
          let mspaceBoxSup = mspacesSup.at(-1).getBoundingClientRect();
          // Assuming mspace is supported and no linebreaking happens, the
          // distance between the base and last superscript should be at least
          // width=10px times the number of mspaces. Assuming each superscript
          // is shifted up by at least 1px from its base, the baselines shift
          // should be at least the sum of these shifts. Idem for subscript,
          // mutatis mutandis.
          this._has_mmultiscripts =
            (mspaceBoxSup.right - mspaceBaseBox.left) >= 10 * mspacesSup.length &&
            (mspaceBoxSub.right - mspaceBaseBox.left) >= 10 * mspacesSub.length &&
            (mspaceBaseBox.top - mspaceBoxSup.top) >= mspacesSup.length - 1 &&
            (mspaceBoxSub.top - mspaceBaseBox.top) >= mspacesSub.length - 1;
          document.body.removeChild(math);
        }
        return this._has_mmultiscripts;
    },

    "has_mn": function() {
      if (!this.hasOwnProperty("_has_mn")) {
        document.body.insertAdjacentHTML("beforeend", "<math></math>");
        const math = document.body.lastElementChild;
        this._has_mn = layout_as_mtext(math, "mn");
        document.body.removeChild(math);
      }
      return this._has_mn;
    },

    "has_mo": function() {
      if (!this.hasOwnProperty("_has_mo")) {
        document.body.insertAdjacentHTML("beforeend", "<math></math>");
        const math = document.body.lastElementChild;
        // mo has many features, we only check the most basic one (operator
        // spacing) on top of the mtext layout check.
        this._has_mo = layout_as_mtext(math, "mo") && this.has_operator_spacing();
        document.body.removeChild(math);
      }
      return this._has_mo;
    },

    "has_mover": function() {
        if (!this.hasOwnProperty("_has_mover")) {
          document.body.insertAdjacentHTML("beforeend", `
<math>
  <mover>
    <mspace width="20px"></mspace>
    <mspace width="20px"></mspace>
  </mover>
  <mover>
    <mspace width="40px"></mspace>
    <mspace width="40px"></mspace>
  </mover>
</math>`);
            let math = document.body.lastElementChild;
            let mover = math.getElementsByTagName("mover");
            // width_delta will be 20px per MathML, 2 * 20 = 40px if mover does
            // not stack its children and 0px if mspace is not supported.
            let width_delta =
                mover[1].getBoundingClientRect().width -
                mover[0].getBoundingClientRect().width;
            this._has_mover = is_approx_equals(width_delta, 20);
            document.body.removeChild(math);
        }
        return this._has_mover;
    },

    "has_mpadded": function() {
        // FIXME: Improve feature detection.
        return this.has_mspace();
    },

    "has_mphantom": function() {
      if (!this.hasOwnProperty("_has_mphantom")) {
        document.body.insertAdjacentHTML("beforeend",
                                         "<math><mphantom></mphantom></math>");
        const math = document.body.lastElementChild;
        const mphantom = math.firstElementChild;
        this._has_mphantom =
          window.getComputedStyle(mphantom).visibility === "hidden" &&
          layout_as_mrow(mphantom);
        document.body.removeChild(math);
      }
      return this._has_mphantom;
    },

    "has_mprescripts": function() {
      if (!this.hasOwnProperty("_has_mprescripts")) {
        document.body.insertAdjacentHTML("beforeend", `
<math>
  <mmultiscripts>
    <mspace width="10px" height="5px" depth="5px"></mspace>
    <mspace width="10px" height="5px" depth="5px"></mspace>
    <mspace width="10px" height="5px" depth="5px"></mspace>
    <mprescripts/>
    <mspace width="10px" height="5px" depth="5px"></mspace>
    <mspace width="10px" height="5px" depth="5px"></mspace>
  </mmultiscripts>
</math>`);
        let math = document.body.lastElementChild;
        let mspaces = Array.from(math.getElementsByTagName("mspace"));
        let baseBox = mspaces[0].getBoundingClientRect();
        let lastSuperScriptBox = mspaces.at(-1).getBoundingClientRect();
        // Verify the <mprescripts/> marker will tell the last child is a
        // presuperscript i.e. positioned as expected with respect to the base.
        this._has_mprescripts =
          lastSuperScriptBox.left + 10 <= baseBox.left &&
          lastSuperScriptBox.bottom < baseBox.bottom;
        document.body.removeChild(math);
      }
      return this._has_mprescripts;
    },

    "has_mroot": function() {
        // FIXME: Improve feature detection.
        return this.has_msqrt();
    },

    "has_mrow": function() {
      if (!this.hasOwnProperty("_has_mrow")) {
        document.body.insertAdjacentHTML("beforeend", "<math><mrow></mrow></math>");
        const math = document.body.lastElementChild;
        const mrow = math.firstElementChild;
        this._has_mrow = layout_as_mrow(mrow);
        document.body.removeChild(math);
      }
      return this._has_mrow;
    },

    "has_ms": function() {
      if (!this.hasOwnProperty("_has_ms")) {
        document.body.insertAdjacentHTML("beforeend", "<math></math>");
        const math = document.body.lastElementChild;
        this._has_ms = layout_as_mtext(math, "ms");
        document.body.removeChild(math);
      }
      return this._has_ms;
    },

    "has_mspace": function() {
        // https://w3c.github.io/mathml-core/#space-mspace
        if (!this.hasOwnProperty("_has_mspace")) {
            document.body.insertAdjacentHTML("beforeend", "<math>\
<mspace></mspace>\
<mspace width='20px'></mspace>\
</math>");
            var math = document.body.lastElementChild;
            // The width attribute will add 20px per MathML and none if not supported.
            this._has_mspace =
                math.lastChild.getBoundingClientRect().width -
                math.firstChild.getBoundingClientRect().width > 10;
            document.body.removeChild(math);
        }
        return this._has_mspace;
    },

    "has_msqrt": function() {
        if (!this.hasOwnProperty("_has_msqrt")) {
            document.body.insertAdjacentHTML("beforeend", "<math>\
<mrow style='font-size: 20px !important'>\
  <mtext>A</mtext>\
</mrow>\
<msqrt style='font-size: 20px !important'>\
  <mtext>A</mtext>\
</msqrt>\
</math>");
            var math = document.body.lastElementChild;
            // The radical symbol will make msqrt wider than mrow, if the former is supported.
            this._has_msqrt =
                math.lastElementChild.getBoundingClientRect().width -
                math.firstElementChild.getBoundingClientRect().width > 5;
            document.body.removeChild(math);
        }
        return this._has_msqrt;
    },

    "has_mstyle": function() {
      if (!this.hasOwnProperty("_has_mstyle")) {
        document.body.insertAdjacentHTML("beforeend", "<math display='block'><mstyle displaystyle='false'></mstyle></math>");
        const math = document.body.lastElementChild;
        const mstyle = math.firstElementChild;
        this._has_mstyle =
          window.getComputedStyle(mstyle).mathStyle === 'compact' &&
          layout_as_mrow(mstyle);
        document.body.removeChild(math);
      }
      return this._has_mstyle;
    },

    "has_msub": function() {
        if (!this.hasOwnProperty("_has_msub")) {
            document.body.insertAdjacentHTML("beforeend", `
<math>
  <msub style="font-size: 10px">
    <mspace width="10px" height="5px" depth="5px"></mspace>
    <msub style="font-size: 10px">
      <mspace width="10px" height="5px" depth="5px"></mspace>
      <msub style="font-size: 10px">
        <mspace width="10px" height="5px" depth="5px"></mspace>
        <msub style="font-size: 10px">
          <mspace width="10px" height="5px" depth="5px"></mspace>
          <msub style="font-size: 10px">
            <mspace width="10px" height="5px" depth="5px"></mspace>
            <msub style="font-size: 10px">
              <mspace width="10px" height="5px" depth="5px"></mspace>
              <mspace width="10px" height="5px" depth="5px"></mspace>
            </msub>
          </msub>
        </msub>
      </msub>
    </msub>
  </msub>
</math>`);
          let math = document.body.lastElementChild;
          let mspaces = Array.from(math.getElementsByTagName("mspace"));
          let mspaceBaseBox = mspaces[0].getBoundingClientRect();
          let mspaceSubBox = mspaces.at(-1).getBoundingClientRect();
          // Assuming mspace is supported and no linebreaking happens, the
          // distance between the base and last subscript should be at least
          // width=10px times the number of mspaces. Assuming each subscript is
          // shifted down by at least 1px from its base, the baselines shift
          // should be at least the sum of these shifts.
          this._has_msub =
            (mspaceSubBox.right - mspaceBaseBox.left) >= 10 * mspaces.length &&
            (mspaceSubBox.top - mspaceBaseBox.top) >= mspaces.length - 1;
          document.body.removeChild(math);
        }
        return this._has_msub;
    },

    "has_msubsup": function() {
        if (!this.hasOwnProperty("_has_msubsup")) {
          document.body.insertAdjacentHTML("beforeend", `
<math>
  <msubsup style="font-size: 10px">
    <mspace width="10px" height="5px" depth="5px"></mspace>
    <msubsup style="font-size: 10px">
      <mspace width="10px" height="5px" depth="5px"></mspace>
      <msubsup style="font-size: 10px">
        <mspace width="10px" height="5px" depth="5px"></mspace>
        <msubsup style="font-size: 10px">
          <mspace width="10px" height="5px" depth="5px"></mspace>
          <mspace width="10px" height="5px" depth="5px"></mspace>
          <mrow></mrow>
        </msubsup>
        <mrow></mrow>
      </msubsup>
      <mrow></mrow>
    </msubsup>
    <msubsup style="font-size: 10px">
      <mspace width="10px" height="5px" depth="5px"></mspace>
      <mrow></mrow>
      <msubsup style="font-size: 10px">
        <mspace width="10px" height="5px" depth="5px"></mspace>
        <mrow></mrow>
        <msubsup style="font-size: 10px">
          <mspace width="10px" height="5px" depth="5px"></mspace>
          <mrow></mrow>
          <mspace width="10px" height="5px" depth="5px"></mspace>
        </msubsup>
      </msubsup>
    </msubsup>
  </msubsup>
</math>`);
          let math = document.body.lastElementChild;
          let msubsup = math.firstElementChild;
          let mspaceBaseBox = msubsup.children[0].getBoundingClientRect();
          let mspacesSub = Array.from(msubsup.children[1].getElementsByTagName("mspace"));
          let mspacesSup = Array.from(msubsup.children[2].getElementsByTagName("mspace"));
          let mspaceBoxSub = mspacesSub.at(-1).getBoundingClientRect();
          let mspaceBoxSup = mspacesSup.at(-1).getBoundingClientRect();
          // Assuming mspace is supported and no linebreaking happens, the
          // distance between the base and last superscript should be at least
          // width=10px times the number of mspaces. Assuming each superscript
          // is shifted up by at least 1px from its base, the baselines shift
          // should be at least the sum of these shifts. Idem for subscript,
          // mutatis mutandis.
          this._has_msubsup =
            (mspaceBoxSup.right - mspaceBaseBox.left) >= 10 * mspacesSup.length &&
            (mspaceBoxSub.right - mspaceBaseBox.left) >= 10 * mspacesSub.length &&
            (mspaceBaseBox.top - mspaceBoxSup.top) >= mspacesSup.length - 1 &&
            (mspaceBoxSub.top - mspaceBaseBox.top) >= mspacesSub.length - 1;
          document.body.removeChild(math);
        }
        return this._has_msubsup;
    },

    "has_msup": function() {
        if (!this.hasOwnProperty("_has_msup")) {
            document.body.insertAdjacentHTML(`beforeend`, `
<math>
  <msup style="font-size: 10px">
    <mspace width="10px" height="5px" depth="5px"></mspace>
    <msup style="font-size: 10px">
      <mspace width="10px" height="5px" depth="5px"></mspace>
      <msup style="font-size: 10px">
        <mspace width="10px" height="5px" depth="5px"></mspace>
        <msup style="font-size: 10px">
          <mspace width="10px" height="5px" depth="5px"></mspace>
          <msup style="font-size: 10px">
            <mspace width="10px" height="5px" depth="5px"></mspace>
            <msup style="font-size: 10px">
              <mspace width="10px" height="5px" depth="5px"></mspace>
              <mspace width="10px" height="5px" depth="5px"></mspace>
            </msup>
          </msup>
        </msup>
      </msup>
    </msup>
  </msup>
</math>`);
          let math = document.body.lastElementChild;
          let mspaces = Array.from(math.getElementsByTagName("mspace"));
          let mspaceBaseBox = mspaces[0].getBoundingClientRect();
          let mspaceSupBox = mspaces.at(-1).getBoundingClientRect();
          // Assuming mspace is supported and no linebreaking happens, the
          // distance between the base and last superscript should be at least
          // width=10px times the number of mspaces. Assuming each superscript
          // is shifted up by at least 1px from its base, the baselines shift
          // should be at least the sum of these shifts.
          this._has_msup =
            (mspaceSupBox.right - mspaceBaseBox.left) >= 10 * mspaces.length &&
            (mspaceBaseBox.top - mspaceSupBox.top) >= mspaces.length - 1;
          document.body.removeChild(math);
        }
        return this._has_msup;
    },

    "has_mtable": function() {
        // FIXME: Improve feature detection.
        return this.has_mspace();
    },

    "has_mtd": function() {
      if (!this.hasOwnProperty("_has_mtd")) {
        document.body.insertAdjacentHTML("beforeend", "<math><mtable><mtr><mtd></mtd></mtr></mtable></math>");
        const math = document.body.lastElementChild;
        const mtd = math.getElementsByTagName("mtd")[0];
        this._has_mtd = window.getComputedStyle(mtd).display == "table-cell";
        this._has_mtd = this._has_mtd && layout_as_mrow(mtd);
        document.body.removeChild(math);
      }
      return this._has_mtd;
    },

    "has_mtext": function() {
      if (!this.hasOwnProperty("_has_mtext")) {
        document.body.insertAdjacentHTML("beforeend", "<math></math>");
        const math = document.body.lastElementChild;
        this._has_mtext = layout_as_mtext(math, "mtext");
        document.body.removeChild(math);
      }
      return this._has_mtext;
    },

    "has_mtr": function() {
        // FIXME: Improve feature detection.
        return this.has_mspace();
    },

    "has_munder": function() {
        if (!this.hasOwnProperty("_has_munder")) {
          document.body.insertAdjacentHTML("beforeend", `
<math>
  <munder>
    <mspace width="20px"></mspace>
    <mspace width="20px"></mspace>
  </munder>
  <munder>
    <mspace width="40px"></mspace>
    <mspace width="40px"></mspace>
  </munder>
</math>`);
            let math = document.body.lastElementChild;
            let munder = math.getElementsByTagName("munder");
            // width_delta will be 20px per MathML, 2 * 20 = 40px if munder
            // does not stack its children and 0px if mspace is not supported.
            let width_delta =
                munder[1].getBoundingClientRect().width -
                munder[0].getBoundingClientRect().width;
            this._has_munder = is_approx_equals(width_delta, 20);
            document.body.removeChild(math);
        }
        return this._has_munder;
    },

    "has_munderover": function() {
        if (!this.hasOwnProperty("_has_munderover")) {
            document.body.insertAdjacentHTML("beforeend", "<math>\
<munderover>\
  <mspace width='20px'></mspace>\
  <mspace width='20px'></mspace>\
  <mspace width='20px'></mspace>\
</munderover>\
<munderover>\
  <mspace width='40px'></mspace>\
  <mspace width='40px'></mspace>\
  <mspace width='40px'></mspace>\
</munderover>\
</math>");
            var math = document.body.lastElementChild;
            var munderover = math.getElementsByTagName("munderover");
            // width_delta will be 20px per MathML, 3 * 20 = 60px if mundeover does not stack its children and 0px if mspace is not supported.
            var width_delta =
                munderover[1].getBoundingClientRect().width -
                munderover[0].getBoundingClientRect().width;
            this._has_munderover = is_approx_equals(width_delta, 20);
            document.body.removeChild(math);
        }
        return this._has_munderover;
    },

    "has_none": function() {
      // In MathML3 <none/> was used as a marker in <mmultiscripts> to indicate
      // an absent script but in MathML Core it's an unknown element essentially
      // equivalent to an empty <mrow>. There isn't much we can test for it.
      // Just return whether mmultiscripts is supported instead.
      return this.has_mmultiscripts();
    },

    "has_semantics": function() {
      if (!this.hasOwnProperty("_has_semantics")) {
        document.body.insertAdjacentHTML("beforeend", "<math display='block'><semantics><mn>1</mn><mn>2</mn></semantics></math>");
        const math = document.body.lastElementChild;
        const semantics = math.firstElementChild;
        this._has_semantics =
          window.getComputedStyle(semantics.children[1]).display === "none";
        semantics.children[1].remove();
        semantics.children[0].remove();
        this._has_semantics = this._has_semantics &&
          layout_as_mrow(semantics, () => {
            // Make sure the second child has a non-none display value, so it
            // takes part into the layout.
            semantics.children[1].style.display =
              window.getComputedStyle(semantics.children[0]).display;
          });
        document.body.removeChild(math);
      }
      return this._has_semantics;
    },

    "has_dir": function() {
        if (!this.hasOwnProperty("_has_dir")) {
            document.body.insertAdjacentHTML("beforeend", "<math style='direction: ltr !important;'>\
<mtext dir='rtl'></mtext>\
</math>");
            var math = document.body.lastElementChild;
            this._has_dir =
                window.getComputedStyle(math.firstElementChild).
                getPropertyValue('direction') === 'rtl';
            document.body.removeChild(math);
        }
        return this._has_dir;
    },

    "has_mathsize": function() {
        if (!this.hasOwnProperty("_has_mathsize")) {
            document.body.insertAdjacentHTML("beforeend", "<math style='font-size: 64px !important;'>\
<mtext mathsize='32px'></mtext>\
</math>");
            var math = document.body.lastElementChild;
            this._has_mathsize =
                window.getComputedStyle(math.firstElementChild).
                getPropertyValue('font-size') === '32px';
            document.body.removeChild(math);
        }
        return this._has_mathsize;
    },

    "has_movablelimits": function() {
        if (!this.hasOwnProperty("_has_movablelimits")) {
            document.body.insertAdjacentHTML("beforeend", "<math>\
<munder>\
  <mo style='font-size: 30px !important' movablelimits='false'>A</mo>\
  <mspace width='100px'></mspace>\
</munder>\
<munder>\
  <mo style='font-size: 30px !important' movablelimits='true'>A</mo>\
  <mspace width='100px'></mspace>\
</munder>\
</math>");
            var math = document.body.lastElementChild;
            var munder = math.getElementsByTagName("munder");
            // If movablelimits is supported, the <mspace> will be placed next
            // to <mo> rather than below it, so width_delta is about the width
            // of the <mo>.
            var width_delta =
                munder[1].getBoundingClientRect().width -
                munder[0].getBoundingClientRect().width;
            this._has_movablelimits = this.has_munder() && width_delta > 20;
            document.body.removeChild(math);
        }
        return this._has_movablelimits;
    },

    "has_operator_spacing": function() {
        // https://w3c.github.io/mathml-core/#dfn-lspace
        // https://w3c.github.io/mathml-core/#layout-of-mrow
        if (!this.hasOwnProperty("_has_operator_spacing")) {
            document.body.insertAdjacentHTML("beforeend", "<math>\
<mrow>\
  <mn>1</mn><mo lspace='0px' rspace='0px'>+</mo><mn>2</mn>\
</mrow>\
<mrow>\
  <mn>1</mn><mo lspace='20px' rspace='20px'>+</mo><mn>2</mn>\
</mrow>\
</math>");
            var math = document.body.lastElementChild;
            var mrow = math.getElementsByTagName("mrow");
            // lspace/rspace will add 40px per MathML and none if not supported.
            this._has_operator_spacing =
                mrow[1].getBoundingClientRect().width -
                mrow[0].getBoundingClientRect().width > 30;
            document.body.removeChild(math);
        }
        return this._has_operator_spacing;
    },

    ensure_for_match_reftest: function(has_function) {
        if (!document.querySelector("link[rel='match']"))
            throw "This function must only be used for match reftest";
        // Add a little red square at the top left corner if the feature is not supported in order to make match reftest fail.
        if (!this[has_function]()) {
            document.body.insertAdjacentHTML("beforeend", "\
<div style='width: 10px !important; height: 10px !important;\
            position: absolute !important;\
            left: 0 !important; top: 0 !important;\
            background: red !important; z-index: 1000 !important;'></div>");
        }
    }
};
