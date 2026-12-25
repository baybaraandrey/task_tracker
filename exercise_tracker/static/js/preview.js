// Shared by the editor preview and on-demand history rows. Only saved text is input.
(() => {
  const { markdown, math } = document.currentScript.dataset;
  const renders = new WeakMap();
  let parser, engine;
  let queue = Promise.resolve();

  function load(src) {
    return new Promise((resolve, reject) => {
      const script = document.createElement("script");
      script.onload = resolve;
      script.onerror = reject;
      script.src = src;
      document.head.append(script);
    });
  }

  function markdownParser() {
    const md = window.markdownit({ html: false, breaks: true });
    // Uploaded images are shown separately. Notes cannot embed remote images.
    md.disable("image");
    // Keep underscores, backslashes, line breaks and asterisks inside TeX intact.
    md.inline.ruler.before("escape", "tex", (state, silent) => {
      const start = state.pos;
      const delimiters = [["$$", "$$"], ["$", "$"], ["\\(", "\\)"], ["\\[", "\\]"]];
      const pair = delimiters.find(([left]) => state.src.startsWith(left, start));
      if (!pair) return false;
      const [left, right] = pair;
      let end = state.src.indexOf(right, start + left.length);
      while (end !== -1 && state.src[end - 1] === "\\") end = state.src.indexOf(right, end + 1);
      if (end < 0 || end + right.length > state.posMax) return false;
      state.pos = end + right.length;
      if (!silent) state.push("tex", "", 0).content = state.src.slice(start, state.pos);
      return true;
    });
    md.renderer.rules.tex = (tokens, idx) =>
      '<span class="preview-tex">' + md.utils.escapeHtml(tokens[idx].content) + '</span>';
    return md;
  }

  async function loadMath() {
    window.MathJax = {
      startup: { typeset: false },
      tex: {
        packages: ["base", "ams", "noundefined"],
        inlineMath: [["$", "$"], ["\\(", "\\)"]],
        displayMath: [["$$", "$$"], ["\\[", "\\]"]],
      },
    };
    await load(math);
    await window.MathJax.startup.promise;
  }

  window.renderSolution = async (node, text) => {
    // Each invocation owns its target, even if it shares an in-flight library load.
    const version = Symbol();
    renders.set(node, version);
    const current = () => renders.get(node) === version && node.isConnected;
    window.MathJax?.typesetClear?.([node]);
    node.textContent = text || "Nothing to preview yet.";
    node.classList.toggle("is-empty", !text);
    if (!text) return;
    try {
      parser ??= load(markdown).then(markdownParser);
      const md = await parser;
      if (!current()) return;
      // markdown-it escapes raw HTML and rejects unsafe link protocols.
      node.innerHTML = md.render(text);
      const formulas = Array.from(node.querySelectorAll(".preview-tex"));
      if (!formulas.length) return;
      engine ??= loadMath();
      await engine;
      // MathJax shares one document. Serialize typesetting across simultaneous expansions.
      queue = queue.then(() => current() && window.MathJax.typesetPromise(formulas)).catch(() => {});
      await queue;
    } catch {
      // Leave the readable source in place if a renderer cannot load.
      if (!window.markdownit) parser = null;
      if (!window.MathJax?.typesetPromise) engine = null;
    }
  };
})();
