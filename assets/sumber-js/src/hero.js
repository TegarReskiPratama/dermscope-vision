import { mountSkin, webglReady } from "./skin.js";

const LAPIS = {
  lensa: ["Lensa dermoskop", "Lensa pembesar dan cahaya membantu melihat pola di bawah permukaan kulit. Pada dataset ini BCC, BKL, nevi, dan melanoma dibaca sebagai proksi citra dermoskopi."],
  epidermis: ["Epidermis", "Lapisan terluar. Sebagian besar tersusun dari keratinosit, dengan melanosit di bagian dasarnya. Nevi dan melanoma berasal dari melanosit."],
  dermis: ["Dermis", "Jaringan ikat dengan serat kolagen, pembuluh darah, folikel rambut, dan kelenjar keringat."],
  hipodermis: ["Hipodermis", "Lapisan lemak di bawah dermis yang menjadi bantalan dan menahan panas tubuh."],
};

export function mount(root, data, api) {
  const $ = (s) => root.querySelector(s), hero = $(".hero"), canvas = $("canvas"), labels = $(".labels"), lead = $(".lead"), info = $(".info"), bOpen = $("[data-act=open]"), bPlay = $("[data-act=play]");
  const mq = window.matchMedia("(prefers-reduced-motion: reduce)");
  let still = !!data?.kurangi || mq.matches, open = false, playing = !still, chosen = null, scene = null;
  const els = {}, lines = {};
  for (const [k, [name]] of Object.entries(LAPIS)) {
    const b = document.createElement("button"); b.type = "button"; b.className = "lab"; b.textContent = name; b.dataset.k = k; b.setAttribute("aria-pressed", "false"); labels.append(b); els[k] = b;
    const l = document.createElementNS("http://www.w3.org/2000/svg", "path"); lead.append(l); lines[k] = l;
    b.onclick = () => pick(chosen === k ? null : k); b.onpointerenter = () => scene?.highlight(k); b.onpointerleave = () => scene?.highlight(chosen);
  }
  function pick(k) {
    chosen = k; for (const n in els) els[n].setAttribute("aria-pressed", String(n === k)); hero.dataset.pilih = k || "";
    info.innerHTML = ""; if (k) { const h = document.createElement("strong"), p = document.createElement("span"); h.textContent = LAPIS[k][0]; p.textContent = LAPIS[k][1]; info.append(h, p); } info.hidden = !k; scene?.highlight(k);
  }
  function place(pts, S) {
    hero.classList.toggle("ringkas", S.compact); if (S.compact) return;
    const order = ["lensa", "epidermis", "dermis", "hipodermis"]; let prev = -1e9; const right = Math.max(...order.slice(1).map((k) => pts[k][0])) + 34;
    lead.setAttribute("viewBox", `0 0 ${S.w} ${S.h}`);
    for (const k of order) { const [x, y] = pts[k], b = els[k], lx = Math.min(right, S.w - b.offsetWidth - 14), ly = Math.max(y, prev + 40); prev = ly; b.style.transform = `translate(${lx.toFixed(1)}px,${(ly - 15).toFixed(1)}px)`; lines[k].setAttribute("d", `M${x.toFixed(1)} ${y.toFixed(1)} L${(lx - 14).toFixed(1)} ${ly.toFixed(1)} H${(lx - 4).toFixed(1)}`); }
  }
  const sync = () => { bOpen.textContent = open ? "Satukan lapisan" : "Pisahkan lapisan"; bOpen.setAttribute("aria-pressed", String(open)); bPlay.textContent = playing ? "Hentikan gerak" : "Lanjutkan gerak"; bPlay.setAttribute("aria-pressed", String(!playing)); hero.classList.toggle("buka", open); hero.classList.toggle("diam", !playing); };
  bOpen.onclick = () => { open = !open; scene?.open(open); sync(); };
  bPlay.onclick = () => { playing = !playing; scene?.play(playing); sync(); };
  root.querySelectorAll("[data-nav]").forEach((b) => (b.onclick = () => api.kirim("nav", b.dataset.nav)));
  const key = (e) => { if (e.key === "ArrowLeft") scene?.turn(-0.12); else if (e.key === "ArrowRight") scene?.turn(0.12); else return; e.preventDefault(); }; canvas.addEventListener("keydown", key);
  try { if (data?.tanpa_webgl || !webglReady()) throw new Error("tanpa WebGL"); scene = mountSkin(canvas, { host: hero, still, onLabels: place }); hero.classList.add("webgl"); canvas.addEventListener("webglcontextlost", (e) => { e.preventDefault(); hero.classList.remove("webgl"); hero.classList.add("svg"); }); }
  catch { hero.classList.add("svg"); }
  sync(); pick(null); hero.classList.add("siap");
  return { perbarui(d) { const n = !!d?.kurangi || mq.matches; if (n !== still) { still = n; playing = !n; scene?.play(playing); sync(); } }, tutup() { scene?.dispose(); } };
}
