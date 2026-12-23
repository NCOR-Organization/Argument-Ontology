(() => {
  "use strict";
  const byId = id => document.getElementById(id);
  const section = byId("displays");
  const picker = byId("plate-picker");
  const figures = Array.from(section.querySelectorAll("figure"));
  const index = Array.from(section.querySelectorAll(".plate-index a"));
  let current = 0;
  function show(i, record = false) {
    current = (i + figures.length) % figures.length;
    const active = figures[current];
    picker.value = active.id;
    figures.forEach((f, j) => {
      f.hidden = j !== current;
      if (j === current) index[j].setAttribute("aria-current", "location");
      else index[j].removeAttribute("aria-current");
    });
    byId("position").textContent = String(current + 1).padStart(2, "0") + " / " + figures.length;
    if (record) {
      if (location.hash !== "#" + active.id) history.pushState(null, "", "#" + active.id);
      const top = section.getBoundingClientRect().top;
      if (top < -45 || top > window.innerHeight * 0.27) section.scrollIntoView();
    }
  }
  function restore() {
    const i = figures.findIndex(f => "#" + f.id === location.hash);
    if (i !== -1) {
      show(i);
      section.scrollIntoView();
    }
  }
  index.forEach((link, i) => link.addEventListener("click", event => {
    if (event.ctrlKey || event.metaKey || event.altKey || event.shiftKey) return;
    event.preventDefault();
    show(i, true);
  }));
  section.querySelector(".plate-index").addEventListener("keydown", e => {
    if (!["ArrowUp", "ArrowDown", "Home", "End"].includes(e.key)) return;
    e.preventDefault();
    const pos = index.indexOf(e.target);
    show(e.key === "Home" ? 0 : e.key === "End" ? index.length - 1 :
      pos + (e.key === "ArrowUp" ? -1 : 1), true);
    index[current].focus({preventScroll:true});
  });
  byId("back-plate").addEventListener("click", () => show(current - 1, true));
  byId("next-plate").addEventListener("click", () => show(current + 1, true));
  picker.addEventListener("change", () => show(picker.selectedIndex, true));
  byId("save-plate").addEventListener("click", () => {
    const active = figures[current];
    const svg = active.querySelector(".wide").cloneNode(true);
    svg.removeAttribute("class");
    const {width, height} = svg.viewBox.baseVal;
    const paper = document.createElementNS(svg.namespaceURI, "rect");
    for (const [k, v] of Object.entries({y:-36, width, height:height + 66, fill:"white"})) {
      paper.setAttribute(k, v);
    }
    svg.querySelector("desc").after(paper);
    svg.setAttribute("width", width);
    svg.setAttribute("height", height + 66);
    svg.setAttribute("viewBox", "0 -36 " + width + " " + (height + 66));
    function label(text, y, size) {
      const t = document.createElementNS(svg.namespaceURI, "text");
      t.setAttribute("x", "12");
      t.setAttribute("y", y);
      t.setAttribute("font-size", size);
      t.setAttribute("fill", "#20365c");
      t.textContent = text;
      svg.append(t);
    }
    label("Fig. " + (current + 1) + "   " + active.querySelector("h3").textContent, -9, 21);
    label("Adapted from Beverley et al., ARGO: A Reference Ontology for Arguments (2026 manuscript).", height + 20, 13);
    const blob = new Blob([new XMLSerializer().serializeToString(svg)], {type:"image/svg+xml"});
    const a = document.createElement("a");
    a.download = "ARGO-" + active.id + ".svg";
    a.href = URL.createObjectURL(blob);
    document.body.append(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(a.href), 30000);
  });
  show(0);
  window.addEventListener("hashchange", restore);
  window.addEventListener("load", () => requestAnimationFrame(restore), {once:true});
})();
