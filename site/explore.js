(() => {
  "use strict";
  const one = s => document.querySelector(s);
  const all = s => Array.from(document.querySelectorAll(s));
  const byId = id => document.getElementById(id);
  const input = byId("filter");
  const kind = byId("kind");
  const list = byId("terms");
  const entries = all(".entry");
  const keys = new Map(entries.map(a => [a.hash.slice(1), a]));
  const section = byId("vocabulary");
  const menu = one(".toggle");
  const readHash = () => location.hash.slice(1);
  const qualify = id => !!id && keys.has(id);
  const oldLinks = {Class:"class", ObjectProperty:"object", AnnotationProperty:"annotation"};
  let active = "";
  let hideToast;
  function message(str) {
    const box = byId("toast");
    box.textContent = str;
    clearTimeout(hideToast);
    hideToast = setTimeout(() => { box.textContent = ""; }, 2200);
  }
  async function copy(btn) {
    const share = btn.id === "copy-plate";
    const source = share ? null : byId(btn.dataset.source);
    const value = share ? new URL("#" + byId("plate-picker").value, location.origin === "null"
      ? location.href : location.origin + location.pathname).href : source.textContent;
    try {
      await navigator.clipboard.writeText(value);
    } catch (_) {
      if (share) {
        window.prompt("Copy this figure link", value);
        return;
      }
      const selection = window.getSelection();
      const r = document.createRange();
      r.selectNodeContents(source);
      selection.removeAllRanges();
      selection.addRange(r);
      let copied = false;
      try { copied = document.execCommand("copy"); } catch (_) {}
      if (!copied) {
        message("Text selected. Use your device’s copy command.");
        return;
      }
      selection.removeAllRanges();
    }
    const use = btn.querySelector("use");
    use.setAttribute("href", "#tick");
    message("Copied to clipboard");
    setTimeout(() => use.setAttribute("href", share ? "#object" : "#copy"), 1500);
  }
  function select(id) {
    active = id;
    for (const [key, item] of keys) {
      const show = key === id;
      byId(key).hidden = !show;
      if (show) item.setAttribute("aria-current", "true");
      else item.removeAttribute("aria-current");
    }
    byId("none").hidden = !!id;
    if (id) {
      const item = keys.get(id);
      const top = item.offsetTop;
      if (top < list.scrollTop || top + item.offsetHeight > list.scrollTop + list.clientHeight) {
        list.scrollTop = top - (list.clientHeight - item.offsetHeight) / 2;
      }
    }
  }
  function filter(preferred = active, reset = false) {
    if (reset) { kind.value = "all"; input.value = ""; }
    const query = input.value.trim().replace(/^<|>$/g, "");
    const words = query.toLowerCase().replace(/^argo:/, "").split(/\s+/);
    let first = "", count = 0;
    for (const [key, item] of keys) {
      const match = /^https?:/i.test(query)
        ? [item.dataset.iri, byId("url-" + key).textContent].includes(query)
        : words.every(word => item.dataset.filter.toLowerCase().includes(word));
      item.hidden = (kind.value !== "all" && item.dataset.kind !== kind.value) || !match;
      if (!item.hidden) { count++; if (!first) first = key; }
    }
    byId("count").textContent = count + (count === 1 ? " term" : " terms");
    select(qualify(preferred) && !keys.get(preferred).hidden ? preferred : first);
    one(".explorer").classList.toggle("empty", count === 0);
  }
  function goToHash() {
    const hash = readHash();
    if (qualify(hash)) {
      filter(hash, true);
      section.scrollIntoView();
    } else if (Object.hasOwnProperty.call(oldLinks, hash)) {
      input.value = "";
      kind.value = oldLinks[hash];
      filter("");
      section.scrollIntoView();
    } else if (hash === "top") {
      window.scrollTo(0, 0);
    }
  }
  function highlight() {
    const top = one(".mast").offsetHeight + 90;
    const atBottom = window.scrollY + window.innerHeight > document.documentElement.scrollHeight - 3;
    const here = all("main>section").filter(s => s.getBoundingClientRect().top <= top);
    const id = atBottom ? "resources" : here.length ? here[here.length - 1].id : "overview";
    for (const link of all("nav a[href^='#']")) {
      if (link.hash.slice(1) === id) link.setAttribute("aria-current", "location");
      else link.removeAttribute("aria-current");
    }
  }
  function pick(el) {
    const id = el.hash.slice(1);
    if (keys.get(id).hidden) filter(id, true);
    else select(id);
    if (readHash() !== id) history.pushState(null, "", "#" + id);
    const top = section.getBoundingClientRect().top;
    if (!el.closest(".explorer") || top < -100 || top > window.innerHeight/2) section.scrollIntoView();
    if (el.closest("article")) keys.get(id).focus({preventScroll:true});
    highlight();
  }
  function updateFilter() {
    filter();
    if (qualify(readHash()) || Object.hasOwnProperty.call(oldLinks, readHash())) {
      history.replaceState(null, "", active ? "#" + active : "#vocabulary");
    }
  }
  document.addEventListener("click", event => {
    const el = event.target.closest("a,button");
    if (!event.target.closest(".toggle")) menu.setAttribute("aria-expanded", "false");
    if (!el) return;
    if (el === menu) menu.setAttribute("aria-expanded", menu.getAttribute("aria-expanded") === "false" ? "true" : "false");
    if (el.dataset.source || el.id === "copy-plate") copy(el);
    if (el.dataset.mode) {
      for (const b of all("[data-mode]")) {
        b.setAttribute("aria-pressed", b === el ? "true" : "false");
        byId(b.dataset.mode).hidden = b !== el;
      }
    }
    if (el.matches("a[href^='#ARG_']") && !event.metaKey && !event.ctrlKey && !event.shiftKey && !event.altKey) {
      event.preventDefault();
      pick(el);
    }
  });
  input.addEventListener("input", updateFilter);
  kind.addEventListener("change", updateFilter);
  byId("reset").addEventListener("click", () => { filter("", true); input.focus(); });
  document.addEventListener("keydown", event => {
    if (event.key === "Escape" && menu.getAttribute("aria-expanded") === "true") {
      menu.setAttribute("aria-expanded", "false");
      menu.focus();
    }
    if (event.target === input && event.key === "Enter" && active) {
      keys.get(active).focus();
      pick(keys.get(active));
    }
    const item = event.target.closest(".entry");
    if (!item || !["ArrowDown","ArrowUp","Home","End"].includes(event.key)) return;
    event.preventDefault();
    const shown = entries.filter(e => !e.hidden);
    const index = event.key === "Home" ? 0 : event.key === "End" ? shown.length - 1 :
      shown.indexOf(item) + (event.key === "ArrowDown" ? 1 : -1);
    if (shown[index]) { shown[index].focus({preventScroll:true}); pick(shown[index]); }
  });
  byId("turtle").hidden = true;
  document.documentElement.classList.add("enhanced");
  function adapt() {
    input.placeholder = innerWidth < 510 ? "Search terms" : "Search terms or identifiers";
    highlight();
  }
  window.addEventListener("resize", adapt);
  window.addEventListener("scroll", highlight, { passive:true });
  window.addEventListener("hashchange", goToHash);
  filter(readHash());
  adapt();
  window.addEventListener("load", () => requestAnimationFrame(() => { goToHash(); highlight(); }), {once:true});
})();
