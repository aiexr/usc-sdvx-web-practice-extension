(() => {
  if (globalThis.closePractice) return globalThis.closePractice();
  const host = document.createElement("div");
  const root = host.attachShadow({mode: "open"});
  root.innerHTML = `
    <style>
      :host { all: initial; position: fixed; z-index: 2147483647; left: 12px; bottom: 16px;
        width: 231px; font: 14px/1.4 system-ui,sans-serif; color: #f5f7ff; color-scheme: dark }
      section { background: #101224; border: 1px solid #383b57; border-radius: 16px;
        box-shadow: 0 10px 40px #0009; padding: 14px }
      header,main {display:flex; align-items:center; gap:10px}
      header {font-weight:700}
      header span {color:#64e5ec;font-size:20px}
      button,input {font:inherit;color:inherit;cursor:pointer;border:0;border-radius:8px}
      button {padding:6px;background:transparent}
      button:hover {background:#292c46}
      #close {margin-left:auto;font-size:19px;line-height:1;color:#bac1d9}
      #song {white-space:nowrap;overflow:hidden;text-overflow:ellipsis;color:#bbc1dd;margin:6px 0 14px}
      main label {flex:1;color:#aab2cf;font-size:11px;letter-spacing:1.2px;font-weight:650}
      #focusRow {align-items:center;gap:8px;margin:0 0 12px;font-size:13px;cursor:pointer}
      #focusRow:not([hidden]) {display:flex}
      #focus {width:16px;height:16px;margin:0;accent-color:#6de2eb}
      main input {box-sizing:border-box;width:100%;display:block;font:600 22px ui-monospace,monospace;
        padding:8px;margin-top:5px;background:#070919;border:1px solid #353959;cursor:text}
      input:focus {outline:1px solid #63e2ef}
      #clear {margin-top:18px;color:#c8d1f1;font-size:20px}
      p {font-size:13px;color:#b5bdda;margin:12px 0;min-height:36px}
      p.error {color:#ffb6c4}
      #play {width:100%;font-weight:700;background:#6de2eb;color:#091723;padding:11px}
      #play:hover {background:#aaf8ff}
      #play:disabled {background:#272b43;color:#919bb9;cursor:default}
    </style>
    <section aria-label="USC practice loop">
      <header><span>↻</span>USC Practice<button id="close" aria-label="Close">×</button></header>
      <div id="song"></div>
      <main>
        <label>START<input type="number" min="1" max="9999" placeholder="—"></label>
        <label>END<input type="number" min="1" max="9999" placeholder="—"></label>
        <button id="clear" aria-label="Reset range" title="Reset range">↺</button>
      </main>
      <p role="status" aria-live="polite"></p>
      <label id="focusRow" hidden><input type="checkbox" id="focus">Focus USC after launch</label>
      <button id="play" disabled>▶ &nbsp; Play in USC</button>
    </section>`;
  document.body.append(host);
  const [start, end] = root.querySelectorAll("main input");
  const focus = root.querySelector("#focus");
  if ((navigator.userAgentData?.platform || navigator.platform).startsWith("Win")) {
    chrome.storage.local.get({focusUSC:false}).then(({focusUSC}) => {
      focus.checked = focusUSC === true;
      root.querySelector("#focusRow").hidden = false;
    });
    focus.onchange = () => chrome.storage.local.set({focusUSC:focus.checked});
  }
  const status = root.querySelector("p");
  const play = root.querySelector("#play");
  const events = new AbortController();
  const options = {capture:true, signal:events.signal};
  const layer = document.createElement("div");
  layer.style.cssText = "position:absolute;inset:0;pointer-events:none";
  let image, src, info, lastMeta, regions = [], selected = [], down, hover, busy = false;
  const currentImage = () => document.querySelector('img[draggable="false"][src^="blob:"]');

  function chart() {
    const song = location.pathname.match(/^\/song\/(\d+)\/?$/)?.[1];
    const heading = document.querySelector("h1");
    const button = document.querySelector("button.ring-1:has(span.uppercase)");
    const title = heading?.textContent.trim();
    const artist = heading?.nextElementSibling?.textContent.trim();
    const difficulty = button?.children[0]?.textContent.trim().toUpperCase();
    const level = parseInt(button?.children[1]?.textContent, 10);
    if (song && title && artist && difficulty && level) return {song,title,artist,difficulty,level};
  }
  function current() {
    return info && image && image.isConnected && image === currentImage() && src === image.src &&
      JSON.stringify(info) === JSON.stringify(chart());
  }
  function paint() {
    const a = start.valueAsNumber, b = end.valueAsNumber || hover || a;
    for (const {number, node} of selected) {
      const active = number >= Math.min(a,b) && number <= Math.max(a,b);
      const hot = number === hover;
      node.style.display = active || hot ? "block" : "none";
      node.style.background = active ? "#57e4f329" : "#fff2";
      node.style.boxShadow = hot ? "inset 0 0 0 2px #fff" : "inset 0 0 0 2px #65e6f3";
    }
  }
  function show(message, error = false) {
    status.className = error ? "error" : "";
    status.textContent = message;
  }
  function update() {
    const a = start.valueAsNumber, b = end.valueAsNumber;
    play.disabled = busy || !info || !a || !b || !start.validity.valid || !end.validity.valid || b < a;
    if (!info) show("Open a song and wait for its chart to load.");
    else if (!a || !b) show(regions.length ? (!a ? "Click a starting measure. Drag to pan the chart." :
      "Click the last measure to include in the loop.") : "Enter the measure numbers manually.");
    else if (play.disabled && !busy) show("Check the measure range.", true);
    else show((b-a+1) + (a === b ? " measure" : " measures") + " · Both ends included");
    paint();
  }
  function clear() {
    start.value = end.value = "";
    down = hover = null;
    update();
  }
  function sync() {
    if (current()) return;
    if (!location.pathname.startsWith("/song/")) return close();
    const next = currentImage(), meta = chart();
    layer.remove();
    info = null;
    regions = selected = [];
    if (next?.naturalWidth && next.complete && meta && (next !== image || next.src !== src || JSON.stringify(meta) === lastMeta)) {
      image = next;
      src = image.src;
      info = meta;
      lastMeta = JSON.stringify(meta);
      try { regions = measureRegions(image); } catch { regions = []; }
      layer.replaceChildren();
      for (const region of regions) {
        if (region.boundary) continue;
        const node = document.createElement("div");
        node.style.cssText = "position:absolute;display:none;border-radius:5px;width:191px;left:" +
          region.x + "px;top:" + region.top + "px;height:" + (region.bottom-region.top) + "px";
        selected.push({number: region.number, node});
        layer.append(node);
      }
      image.parentElement.append(layer);
    }
    root.querySelector("#song").textContent = info ? info.difficulty + " " + info.level + "  ·  " + info.title : "";
    clear();
  }
  function locate(event) {
    if (!info || !image.parentElement.parentElement.contains(event.target)) return;
    const r = image.getBoundingClientRect();
    return measureAt(regions, (event.clientX-r.left)*image.naturalWidth/r.width,
      (event.clientY-r.top)*image.naturalHeight/r.height)?.number;
  }
  function close() {
    events.abort();
    clearInterval(timer);
    layer.remove();
    host.remove();
    delete globalThis.closePractice;
  }
  globalThis.closePractice = close;
  const timer = setInterval(sync, 300);
  root.querySelector("#close").onclick = close;
  root.querySelector("#clear").onclick = clear;
  start.oninput = end.oninput = update;
  document.addEventListener("keydown", e => { if (e.key === "Escape") close(); }, options);
  document.addEventListener("pointerdown", e => {
    down = e.isTrusted && !e.button && locate(e) ? {x:e.clientX,y:e.clientY} : null;
  }, options);
  document.addEventListener("pointermove", e => {
    if (down && Math.hypot(e.clientX-down.x,e.clientY-down.y) > 5) down = null;
    const n = e.buttons ? undefined : locate(e);
    if (hover !== n) { hover = n; paint(); }
  }, options);
  document.addEventListener("pointerup", e => {
    if (!down || busy || !e.isTrusted || !current()) return;
    down = null;
    const n = locate(e);
    if (!n) return;
    if (!start.value || end.value) {
      start.value = n;
      end.value = "";
    } else {
      end.value = Math.max(n, start.valueAsNumber);
      start.value = Math.min(n, start.valueAsNumber);
    }
    update();
  }, options);
  play.onclick = async e => {
    if (!e.isTrusted || busy || play.disabled || !current()) return;
    const request = {action:"play", ...info, start:start.valueAsNumber, end:end.valueAsNumber, focus:focus.checked};
    busy = play.disabled = focus.disabled = true;
    show("Looking in your USC library…");
    const progress = setTimeout(() => show("Preparing the practice loop in USC…"), 2000);
    const response = await chrome.runtime.sendMessage(request).catch(() => null);
    clearTimeout(progress);
    busy = focus.disabled = false;
    update();
    if (current() && info.song === request.song && info.difficulty === request.difficulty) {
      if (response?.manual || response?.ok) {
        const message = response.manual || "USC launched for measures " + request.start + "–" + request.end + ".";
        const hint = !request.focus || response.focused ? "" : response.focused === false
          ? " Press Alt+Tab to switch to USC." : " Update the Windows helper to enable focus.";
        show(message + hint);
      } else show(response?.error || "Reload this page and try again.", true);
    }
  };
  sync();
})();
