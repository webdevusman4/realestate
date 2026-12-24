/* Dollhouse tour player (plain JS). Still image first, video starts after the page has loaded,
   a room's clips are fetched only when needed. Each clip ends on the exact first frame of the next. */
(function () {
  var MEDIA = "media/";
  var BED = "Wooden flooring, an elegant false ceiling and a built-in wardrobe.";
  var TYPES = {
    a: { name: "Type A", sub: "3 bedrooms", rooms: [
      { id: "bed1", name: "Bedroom 1", size: "11'-6\" × 13'-4\"", text: BED + " Opens onto the terrace.", yaw: 85 },
      { id: "bed2", name: "Bedroom 2", size: "11'-6\" × 13'-4\"", text: BED + " Opens onto the balcony.", yaw: 80 },
      { id: "bed3", name: "Bedroom 3", size: "11'-6\" × 13'-4\"", text: BED + " Attached bath.", yaw: 0 },
      { id: "drawing", name: "Drawing room", size: "14' × 14'", text: "A separate drawing room for guests, away from the family dining and lounge.", yaw: 70 },
      { id: "living", name: "Kitchen, dining & lounge", size: "Open plan", text: "An American kitchen open to the dining and lounge area.", yaw: -39 } ] },
    b: { name: "Type B", sub: "2 bedrooms", rooms: [
      { id: "bed1", name: "Bedroom 1", size: "11'-6\" × 16'", text: BED + " Attached bath.", yaw: 75 },
      { id: "bed2", name: "Bedroom 2", size: "11'-6\" × 16'", text: BED + " Attached bath.", yaw: 110 },
      { id: "drawing", name: "Drawing room", size: "12'-6\" × 14'", text: "A separate drawing room for guests.", yaw: 54 },
      { id: "living", name: "Kitchen, dining & lounge", size: "16'-5\" × 11'-6\"", text: "An American kitchen open to the dining and lounge area.", yaw: 14 } ] },
    c: { name: "Type C", sub: "1 bedroom", rooms: [
      { id: "bed", name: "Bedroom", size: "11'-6\" × 16'", text: BED + " Attached bath and terrace.", yaw: 63 },
      { id: "drawing", name: "Drawing room", size: "12'-4\" × 13'-6\"", text: "A separate drawing room for guests.", yaw: 58 },
      { id: "living", name: "Kitchen, dining & TV lounge", size: "15' × 11'-6\"", text: "An American kitchen open to the dining and TV lounge.", yaw: 79 } ] }
  };
  var $ = function (id) { return document.getElementById(id); };
  var v = [$("v0"), $("v1")], cur = 0, poster = $("poster"), loading = $("loading");
  var small = window.matchMedia("(max-width:700px)").matches, reduce = window.matchMedia("(prefers-reduced-motion:reduce)").matches;
  var saveData = navigator.connection && navigator.connection.saveData;
  var st = { type: null, at: "overview", busy: false, queue: null, token: 0 };
  var pano = null;

  function src(t, name, kind) { return MEDIA + t + "/" + name + "-" + kind + (small ? "-480" : "") + ".mp4"; }
  function still(t, name) { return MEDIA + t + "/" + name + ".jpg"; }

  function swapTo(el) { var o = v[1 - v.indexOf(el)]; el.classList.add("on"); o.classList.remove("on"); }
  /* play a clip on the hidden buffer, show it once it can play, call done when it ends */
  function play(url, loop, done, token) {
    var nxt = v[1 - cur], t = setTimeout(function () { loading.hidden = false; }, 600);
    nxt.loop = loop; nxt.onended = null; nxt.src = url;
    function ready() {
      clearTimeout(t); loading.hidden = true; nxt.removeEventListener("canplay", ready);
      if (token !== st.token) return;
      var p = nxt.play(); if (p && p.catch) p.catch(function () { if (done) done(); });
      swapTo(nxt); cur = 1 - cur; poster.style.visibility = "hidden";
      if (done) nxt.onended = done;
    }
    nxt.addEventListener("canplay", ready); nxt.load();
  }

  function go(room) {
    if (!st.type) return;
    if (st.busy) { st.queue = room; return; }
    if (room === st.at) return;
    var t = st.type, from = st.at, token = st.token; st.busy = true; st.queue = null;
    setCard(room); mark(room);
    if (reduce || saveData && false) { poster.src = still(t, room); poster.style.visibility = "visible"; v[0].classList.remove("on"); v[1].classList.remove("on"); st.at = room; st.busy = false; return; }
    function intoRoom() {
      if (room === "overview") { play(src(t, "overview", "loop"), true, null, token); st.at = "overview"; fin(); return; }
      play(src(t, room, "in"), false, function () { play(src(t, room, "loop"), true, null, token); st.at = room; fin(); }, token);
    }
    function fin() { st.busy = false; if (st.queue && st.queue !== st.at) { var q = st.queue; st.queue = null; go(q); } }
    if (from !== "overview") play(src(t, from, "out"), false, function () { st.at = "overview"; intoRoom(); }, token); else intoRoom();
  }

  function mark(room) {
    [].forEach.call($("rooms").children, function (b) { b.setAttribute("aria-pressed", String(b.dataset.room === room)); });
  }
  function setCard(room) {
    var T = TYPES[st.type], r = T.rooms.filter(function (x) { return x.id === room; })[0];
    if (!r) { $("cname").textContent = T.name + " · " + T.sub; $("csize").textContent = "Whole apartment"; $("ctext").textContent = "Tap a room to zoom in, then look around in 360°."; $("b360").hidden = true; return; }
    $("cname").textContent = r.name; $("csize").textContent = r.size; $("ctext").textContent = r.text; $("b360").hidden = false; $("b360").dataset.room = room;
  }

  function build(t) {
    st.token++; st.type = t; st.at = "overview"; st.busy = false; st.queue = null;
    [].forEach.call($("tabs").children, function (b) { b.setAttribute("aria-selected", String(b.dataset.type === t)); });
    var rb = $("rooms"); rb.innerHTML = "";
    var all = document.createElement("button"); all.className = "chip"; all.type = "button"; all.dataset.room = "overview"; all.textContent = "Whole apartment"; rb.appendChild(all);
    TYPES[t].rooms.forEach(function (r) { var b = document.createElement("button"); b.className = "chip"; b.type = "button"; b.dataset.room = r.id; b.textContent = r.name; rb.appendChild(b); });
    [].forEach.call(rb.children, function (b) {
      b.addEventListener("click", function () { go(b.dataset.room); });
      var warm = function () { if (!reduce && !saveData && b.dataset.room !== "overview") fetch(src(t, b.dataset.room, "in")).catch(function () {}); };
      b.addEventListener("pointerenter", warm, { once: true }); b.addEventListener("focus", warm, { once: true });
    });
    v.forEach(function (x) { x.classList.remove("on"); x.removeAttribute("src"); x.load(); });
    poster.style.visibility = "visible"; poster.src = MEDIA + t + "/poster.jpg"; mark("overview"); setCard("overview");
    if (!reduce) {  /* video starts only after the page has loaded and the browser is idle */
      var token = st.token, start = function () { if (token === st.token && st.at === "overview") play(src(t, "overview", "loop"), true, null, token); };
      var kick = function () { (window.requestIdleCallback || function (f) { setTimeout(f, 300); })(start); };
      if (document.readyState === "complete") kick(); else window.addEventListener("load", kick, { once: true });
    }
  }

  function open360(room) {
    var r = TYPES[st.type].rooms.filter(function (x) { return x.id === room; })[0]; if (!r) return;
    var url = MEDIA + st.type + "/" + room + "-360.jpg";
    $("vtitle").textContent = r.name + " · 360°"; $("viewer").hidden = false; document.body.style.overflow = "hidden";
    if (!pano) pano = new Pano($("pcanvas")); pano.reduce = reduce;
    if (pano.ok) { $("pfallback").hidden = true; $("pcanvas").hidden = false; pano.load(url, r.yaw); $("pcanvas").focus(); }
    else { $("pcanvas").hidden = true; $("pfallback").hidden = false; $("pfallback").src = url; $("pfallback").alt = r.name + " panorama"; }
    $("vclose").focus();
  }
  function close360() { $("viewer").hidden = true; document.body.style.overflow = ""; if (pano) pano.stop(); var b = document.querySelector(".chip[aria-pressed=true]"); if (b) b.focus(); }

  Object.keys(TYPES).forEach(function (k) {
    var b = document.createElement("button"); b.className = "tab"; b.type = "button"; b.setAttribute("role", "tab"); b.dataset.type = k;
    b.innerHTML = TYPES[k].name + "<small>" + TYPES[k].sub + "</small>"; b.addEventListener("click", function () { build(k); }); $("tabs").appendChild(b);
  });
  $("b360").addEventListener("click", function () { open360(this.dataset.room); });
  $("vclose").addEventListener("click", close360);
  document.addEventListener("keydown", function (e) {
    if (e.key !== "Escape") return;
    if (!$("viewer").hidden) { close360(); return; }
    // Inside the site's 3D view dialog: let the page close the dialog.
    if (window.parent !== window) window.parent.postMessage("tour3d-close", location.origin);
  });
  build(new URLSearchParams(location.search).get("type") in TYPES ? new URLSearchParams(location.search).get("type") : "a");
})();
