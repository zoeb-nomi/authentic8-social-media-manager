/* V60 Brewers Cup social kit — tiny template runtime (no dependencies).
   A template calls KIT.render(DEFAULTS, optionalBuildFn).
   Data comes from window.POST (set by render.py) or from ?data=<url-encoded JSON>;
   anything missing falls back to the template's DEFAULTS, so every template opens as a sample.

   Bindings inside a template:
     data-bind="key"     → text
     data-src="key"      → <img src>      (paths are relative to the kit folder, e.g. "sample-photos/event-brewing.jpg")
     data-bg="key"       → background-image
     data-show="key"     → element hidden when the value is empty
     data-class="key"    → value added as a class (e.g. award: "gold")
     data-fit[="min"]    → font shrinks until the text fits on one line (min px, default 40)
   When everything (fonts + images) is loaded, <html data-ready="1"> is set; render.py waits for it. */
(function () {
  const qs = new URLSearchParams(location.search);
  const size = qs.get("size") || "portrait";
  document.documentElement.dataset.size = size;

  const get = (o, k) => k.split(".").reduce((v, p) => (v == null ? v : v[p]), o);
  const url = (p) => (!p || /^(https?:|data:|file:|blob:|\/|\.\.\/)/.test(p) ? p : "../" + p);

  function bind(root, d) {
    root.querySelectorAll("[data-bind]").forEach((el) => { const v = get(d, el.dataset.bind); el.textContent = v == null ? "" : v; });
    root.querySelectorAll("[data-src]").forEach((el) => { const v = get(d, el.dataset.src); if (v) el.src = url(v); else el.hidden = true; });
    root.querySelectorAll("[data-bg]").forEach((el) => {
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
    root.querySelectorAll("[data-show]").forEach((el) => { const v = get(d, el.dataset.show); el.hidden = !(Array.isArray(v) ? v.length : v); });
    root.querySelectorAll("[data-class]").forEach((el) => { const v = get(d, el.dataset.class); if (v) el.classList.add(v); });
  }

  function fit() {
    document.querySelectorAll("[data-fit]").forEach((el) => {
      const min = +el.dataset.fit || 40;
      let fs = parseFloat(getComputedStyle(el).fontSize);
      const ps = getComputedStyle(el.parentElement);
      const box = el.parentElement.clientWidth - parseFloat(ps.paddingLeft) - parseFloat(ps.paddingRight);
      while (el.scrollWidth > box && fs > min) { fs -= 2; el.style.fontSize = fs + "px"; }
    });
  }

  async function ready() {
    await document.fonts.ready;
    await Promise.all([...document.images].filter((i) => !i.hidden && i.src).map((i) => i.decode().catch(() => {})));
    const bgs = [...document.querySelectorAll("*")].map((e) => getComputedStyle(e).backgroundImage).join(" ").match(/url\("?[^")]+"?\)/g) || [];
    await Promise.all([...new Set(bgs)].map((u) => { const i = new Image(); i.src = u.replace(/^url\("?|"?\)$/g, ""); return i.decode().catch(() => {}); }));
    fit();
    document.documentElement.dataset.ready = "1";
  }

  window.KIT = {
    size, url, bind,
    render(defaults, build) {
      let data = Object.assign({}, defaults);
      if (qs.get("data")) Object.assign(data, JSON.parse(qs.get("data")));
      if (window.POST) Object.assign(data, window.POST);
      const go = async () => { if (build) await build(data); bind(document, data); ready(); };
      document.readyState === "loading" ? document.addEventListener("DOMContentLoaded", go) : go();
    },
  };
})();
