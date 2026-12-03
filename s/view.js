// Plain share viewer. The shared thing travels in the URL fragment (#v1.<base64url of deflate-raw JSON>),
// which browsers never send to a server: nothing is uploaded or stored anywhere.
// Payload: {"a": app key, "t": title, "svg": "<svg ...>", "n": optional note}
// The SVG is shown through <img>, so any script inside it can never run.
(function () {
  var APPS = {
    plainplan: {name: "PlainPlan", pkg: "com.wihoho.plainplan", what: "floor plan", cta: "Draw your own floor plan free"},
    plainbracket: {name: "PlainBracket", pkg: "com.wihoho.plainbracket", what: "tournament bracket", cta: "Run your own tournament free"}
  };
  var $ = function (id) { return document.getElementById(id); };
  function fail(msg) { $("title").textContent = msg; $("pic").style.display = "none"; }
  function b64(s) {
    s = s.replace(/-/g, "+").replace(/_/g, "/"); while (s.length % 4) s += "=";
    var bin = atob(s), out = new Uint8Array(bin.length);
    for (var i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i);
    return out;
  }
  async function decode(h) {
    if (h.indexOf("v1.") !== 0) throw new Error("bad");
    var stream = new Blob([b64(h.slice(3))]).stream().pipeThrough(new DecompressionStream("deflate-raw"));
    return JSON.parse(await new Response(stream).text());
  }
  var key = document.body.getAttribute("data-app");
  var app = APPS[key];
  var cta = $("cta");
  function store(src) {
    return "https://play.google.com/store/apps/details?id=" + app.pkg +
      "&referrer=" + encodeURIComponent("utm_source=share_link&utm_medium=" + src + "&utm_campaign=" + key);
  }
  cta.textContent = app.cta; cta.href = store("viewer");
  $("brand").textContent = app.name;
  var h = location.hash.slice(1);
  if (!h) return fail("Nothing to show: this link is missing its " + app.what + ".");
  decode(h).then(function (p) {
    if (!p || typeof p.svg !== "string" || p.svg.indexOf("<svg") < 0) throw new Error("bad");
    var title = (typeof p.t === "string" && p.t.trim()) ? p.t.trim().slice(0, 120) : ("A " + app.what);
    $("title").textContent = title;
    document.title = title + " · " + app.name;
    if (typeof p.n === "string" && p.n.trim()) { $("note").textContent = p.n.trim().slice(0, 500); }
    var url = URL.createObjectURL(new Blob([p.svg], {type: "image/svg+xml"}));
    $("pic").src = url; $("pic").alt = title;
    $("dl").href = url; $("dl").download = title.replace(/[^\w\- ]+/g, "").trim().replace(/\s+/g, "-") + ".svg";
    $("dl").style.display = "";
  }).catch(function () { fail("This link looks cut off. Ask the sender to share it again."); });
})();
