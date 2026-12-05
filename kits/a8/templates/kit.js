/* Authentic8 social kit — tiny template runtime (no dependencies).
   A template calls KIT.render(DEFAULTS, optionalBuildFn).
   Data comes from window.POST (set by render.py) or from ?data=<url-encoded JSON>;
   anything missing falls back to the template's DEFAULTS, so every template opens as a sample.

   Bindings inside a template:
     data-bind="key"          → text
     data-keyed="key"         → text, with the words in data.<key>Key shown in red (e.g. title + titleKey)
     data-src="key"           → <img src>   (paths are relative to the kit folder, e.g. "assets/projects/v60-brewers-cup/cupping-table.jpg")
     data-bg="key"            → background-image
     data-show="key"          → element hidden when the value is empty
     data-fit[="min"]         → font shrinks until the text fits on one line (min px, default 40)
     data-lines="n"           → font shrinks until the text fits in n lines
   ?size=portrait|square|story|og picks the canvas; ?theme=dark (or "theme": "dark") the ink version.
   When everything (fonts + images) is loaded, <html data-ready="1"> is set; render.py waits for it. */
(function () {
  const qs = new URLSearchParams(location.search);
  const size = qs.get("size") || "portrait";
  const root = document.documentElement;
  root.dataset.size = size;

  const get = (o, k) => k.split(".").reduce((v, p) => (v == null ? v : v[p]), o);
  const url = (p) => (!p || /^(https?:|data:|file:|blob:|\/|\.\.\/)/.test(p) ? p : "../" + p);
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

  // "Authenticate Digitally" with key "Digitally" → Authenticate <em class="key">Digitally</em>
  function keyed(text, key) {
    const t = esc(text || "");
    if (!key || !String(text).includes(key)) return t;
    const k = esc(key);
    return t.replace(k, `<em class="key">${k}</em>`);
  }

  function bind(scope, d) {
    scope.querySelectorAll("[data-bind]").forEach((el) => { const v = get(d, el.dataset.bind); el.textContent = v == null ? "" : v; });
    scope.querySelectorAll("[data-keyed]").forEach((el) => { const k = el.dataset.keyed; el.innerHTML = keyed(get(d, k), get(d, k + "Key")).replace(/\n/g, "<br>"); });
    scope.querySelectorAll("[data-src]").forEach((el) => { const v = get(d, el.dataset.src); if (v) el.src = url(v); else el.hidden = true; });
    scope.querySelectorAll("[data-bg]").forEach((el) => {
      const k = el.dataset.bg, v = get(d, k); if (!v) return;
      // Added for the Social Media Manager skill: optional <key>Pos ("50% 35%") and <key>Zoom (1 to 2.5) place the photo in its frame.
      const pos = get(d, k + "Pos") || get(d, "position"), zoom = +get(d, k + "Zoom") || 1;
      if (zoom <= 1) { el.style.backgroundImage = `url("${url(v)}")`; if (pos) el.style.backgroundPosition = pos; return; }
      if (getComputedStyle(el).position === "static") el.style.position = "relative";
      el.style.overflow = "hidden"; el.style.backgroundImage = "none";
      const inner = document.createElement("div");
      inner.style.cssText = `position:absolute;inset:0;background:url("${url(v)}") ${pos || "center"}/cover no-repeat;transform:scale(${zoom});transform-origin:${pos || "center"}`;
      el.prepend(inner);
    });
    scope.querySelectorAll("[data-show]").forEach((el) => { const v = get(d, el.dataset.show); el.hidden = !(Array.isArray(v) ? v.length : v); });
  }

  function fit() {
    document.querySelectorAll("[data-fit]").forEach((el) => {
      const min = +el.dataset.fit || 40;
      let fs = parseFloat(getComputedStyle(el).fontSize);
      const ps = getComputedStyle(el.parentElement);
      const box = el.parentElement.clientWidth - parseFloat(ps.paddingLeft) - parseFloat(ps.paddingRight);
      while (el.scrollWidth > box && fs > min) { fs -= 2; el.style.fontSize = fs + "px"; }
    });
    document.querySelectorAll("[data-lines]").forEach((el) => {
      const n = +el.dataset.lines;
      let fs = parseFloat(getComputedStyle(el).fontSize);
      const lh = () => parseFloat(getComputedStyle(el).lineHeight) || fs;
      while (el.getBoundingClientRect().height > n * lh() + 2 && fs > 28) { fs -= 2; el.style.fontSize = fs + "px"; }
    });
  }

  async function ready() {
    await document.fonts.ready;
    await Promise.all([...document.images].filter((i) => !i.hidden && i.src).map((i) => i.decode().catch(() => {})));
    const bgs = [...document.querySelectorAll("*")].map((e) => getComputedStyle(e).backgroundImage).join(" ").match(/url\("?[^")]+"?\)/g) || [];
    await Promise.all([...new Set(bgs)].map((u) => { const i = new Image(); i.src = u.replace(/^url\("?|"?\)$/g, ""); return i.decode().catch(() => {}); }));
    fit();
    root.dataset.ready = "1";
  }

  window.KIT = {
    size, url, esc, keyed, bind,
    render(defaults, build) {
      let data = Object.assign({}, defaults);
      if (qs.get("data")) Object.assign(data, JSON.parse(qs.get("data")));
      if (window.POST) Object.assign(data, window.POST);
      root.dataset.theme = qs.get("theme") || data.theme || "light";
      // the wordmark follows the theme
      document.querySelectorAll("img.mark").forEach((m) => { m.src = url(`assets/brand/authentic8-wordmark-${root.dataset.theme === "dark" ? "white" : "red"}.svg`); });
      const go = async () => { if (build) await build(data); bind(document, data); ready(); };
      document.readyState === "loading" ? document.addEventListener("DOMContentLoaded", go) : go();
    },
  };
})();
