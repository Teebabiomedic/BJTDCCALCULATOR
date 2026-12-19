"""Slow, smooth scroll down to the circuit section when it first appears."""
import streamlit.components.v1 as st_components

_SCRIPT = """
<script>
(function () {
  const top = window.parent, doc = top.document;   // animate on the parent page: a 0-height frame is not repainted
  let tries = 0;
  (function wait() {                                    // the anchor renders a moment after this frame
    const target = doc.getElementById("circuit-anchor");
    if (target) return go(target);
    if (++tries < 40) setTimeout(wait, 100);
  })();
  function go(target) {
  let box = target.parentElement;                       // nearest scrollable ancestor
  while (box && box !== doc.body) {
    const o = getComputedStyle(box).overflowY;
    if ((o === "auto" || o === "scroll") && box.scrollHeight > box.clientHeight) break;
    box = box.parentElement;
  }
  const scroller = box && box !== doc.body ? box : (doc.scrollingElement || doc.documentElement);
  const from = scroller.scrollTop;
  const to = Math.max(0, from + target.getBoundingClientRect().top
                         - (scroller === doc.scrollingElement ? 0 : scroller.getBoundingClientRect().top) - 70);
  const ms = 1400, t0 = top.performance.now();
  const ease = t => t < 0.5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2;
  (function tick(now) {
    const t = Math.min(1, (now - t0) / ms);
    scroller.scrollTop = from + (to - from) * ease(t);
    if (t < 1) top.requestAnimationFrame(tick);
  })(t0);
  }
})();
</script>
"""


def scroll_to_circuit():
    st_components.html(_SCRIPT, height=0)
