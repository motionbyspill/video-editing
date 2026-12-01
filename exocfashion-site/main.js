/* =====================================================================
   Exoc Fashion — data, scroll-driven motion, search, bag
   ===================================================================== */

/* ---------- Data ----------------------------------------------------
   Product photos live in /images. Prices marked TODO were not visible
   in the reference screenshots: confirm them before going live.        */

const CATEGORIES = [
  {
    id: "millinery", name: "Millinery Suppliers", count: "5 products",
    subs: ["Fabrics & Materials", "Exclusive Materials", "Feathers & Trimmings", "Fascinators & Hats", "Tools & Accessories"],
    imgs: ["cat-millinery", "abaca-fabric", "rooster-feathers", "horsehair-crin"],
  },
  {
    id: "beauty", name: "Beauty & Personal Care", count: "20 products",
    subs: ["Hair & Wigs", "Makeup & Tools", "Skincare", "Luxury Beauty", "Fragrance"],
    imgs: ["cat-beauty", "closure-4x4", "tape-ins", "body-wave-closure"],
  },
  {
    id: "apparel", name: "Apparel & Accessories",
    subs: ["Women's Wear", "Men's Wear", "Ethnic Wear", "Jewelry & Accessories", "Luxury & Designer"],
    imgs: ["faux-fur-jacket", "puffer-jacket", "hero-model"],
  },
  {
    id: "footwear", name: "Footwear & Bags",
    subs: ["Women's Shoes", "Men's Shoes", "Handbags", "Luxury Footwear & Bags"],
    tiles: ["Shoes", "Handbags", "Luxury"],
  },
];

const PRODUCTS = [
  // New arrivals
  { id: "fur-jacket",  list: "new",  name: "Faux Fur Collar Cropped Jacket", cat: "Women's Wear", img: "faux-fur-jacket", price: 59.99 /* TODO confirm */, tags: "coat jacket fur brown winter women apparel" },
  { id: "puffer",      list: "new",  name: "Pelted Fur Short Puffer Jacket", cat: "Women's Wear", img: "puffer-jacket", price: 69.99, was: 79.99, tags: "coat jacket puffer black fur hood winter women apparel" },
  { id: "crin",        list: "new",  name: "HorseHair Boning Braid Fascinator Making Millinery Crinoline Crin 17cm Wide", cat: "Millinery Suppliers, Fabrics & Materials", img: "horsehair-crin", price: 3.95 /* TODO confirm */, was: 5.99 /* TODO */, tags: "crin crinoline horsehair braid fabric hat making fascinator millinery colour" },
  { id: "abaca",       list: "new",  name: "Abaca Fabric for Hat Making & Millinery – 1/2m", cat: "Millinery Suppliers, Fabrics & Materials", img: "abaca-fabric", price: 9.0, was: 10.99 /* TODO confirm */, tags: "abaca fabric hat making millinery sinamay material colour bow" },
  // Best sellers
  { id: "feathers",    list: "best", name: "25-30cm Colourful Feather Flower Rooster Feather", cat: "Millinery Suppliers, Feathers & Trimmings", img: "rooster-feathers", price: 1.5, was: 2.25, tags: "feather feathers rooster trimming colourful pink blue hat making fascinator" },
  { id: "closure-4x4", list: "best", name: "4*4 Closure", cat: "Beauty & Personal Care, Hair & Wigs", img: "closure-4x4", price: 50, was: 80, tags: "hair closure 4x4 lace straight black wig" },
  { id: "closure-6x6", list: "best", name: "6*6 Closure", cat: "Beauty & Personal Care, Hair & Wigs", img: "closure-6x6", price: 90, was: 120, tags: "hair closure 6x6 lace straight black wig" },
  { id: "tape-ins",    list: "best", name: "613 Tape-Ins Hair Extensions", cat: "Beauty & Personal Care, Hair & Wigs", img: "tape-ins", price: 75 /* TODO confirm */, was: 95 /* TODO */, tags: "hair extensions tape in blonde 613 wig" },
  // Searchable only
  { id: "body-wave",   list: "",     name: "5*5 Body Wave Closure", cat: "Beauty & Personal Care, Hair & Wigs", img: "body-wave-closure", price: 90 /* TODO confirm */, was: 125 /* TODO */, tags: "hair closure body wave 5x5 lace black wig" },
];

const REVIEWS = [
  { text: "Extremely satisfied with this order. Ordered less than 24 hours ago and my parcel already at my door. Great service. Good competitive pricing. Product are what I ordered in careful packaging and sample 'presents' also included. Excellent business practise.", name: "Carolyn", place: "Manchester" },
  { text: "Every time I purchase online from this store, I receive it within the set time and I never have to worry that it will not arrive in time. The prices are great and I always receive what I order.", name: "Karen", place: "Harrow" },
  { text: "I loved shopping with this store. I made the purchase in the afternoon, and the product was dispatched for delivery on the same day and arrived the next day at my house. The product came very well packaged. I would definitely buy again.", name: "Talita", place: "Florida" },
];

const SEARCH_DEMO = ["gold fascinator for a wedding", "feathers for hat making", "4x4 closure", "fur jacket for winter"];

/* ---------- Helpers ---------- */
const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const gbp = (n) => "£" + n.toFixed(2);
const img = (name) => `images/${name}.jpg`;
const clamp01 = (v) => Math.min(1, Math.max(0, v));
const off = (p) => (p.was ? Math.round((1 - p.price / p.was) * 100) : 0);
const reduceMotion = matchMedia("(prefers-reduced-motion: reduce)").matches;

/* =====================================================================
   Navigation: mega menu, drawer accordion, footer, marquee
   ===================================================================== */
$(".mega").innerHTML = CATEGORIES.map((c) => `
  <div class="mega__item">
    <button class="mega__btn" aria-haspopup="true">${c.name.replace(" & Personal Care", "").replace(" & Accessories", "").replace(" Suppliers", "")}</button>
    <div class="mega__panel">
      <div><h4>${c.name}</h4>${c.subs.map((s) => `<a href="#shop">${s}</a>`).join("")}</div>
      <div class="mega__img">${c.imgs ? `<img src="${img(c.imgs[0])}" alt="" loading="lazy">` : `<div class="fan__card--tile" style="height:100%">${c.tiles[0]}</div>`}</div>
    </div>
  </div>`).join("");

$(".accordion").innerHTML = CATEGORIES.map((c, i) => `
  <button class="acc__head" aria-expanded="false" aria-controls="acc-${i}">
    <span>${c.name}</span><span class="acc__chev" aria-hidden="true"></span>
  </button>
  <div class="acc__body" id="acc-${i}"><div>${c.subs.map((s) => `<a href="#shop">${s}</a>`).join("")}</div></div>`).join("");
$$(".acc__head").forEach((b) => b.addEventListener("click", () => b.setAttribute("aria-expanded", b.getAttribute("aria-expanded") !== "true")));

$(".footer__cols").innerHTML =
  CATEGORIES.slice(0, 3).map((c) => `<div><h4>${c.name}</h4>${c.subs.slice(0, 4).map((s) => `<a href="#shop">${s}</a>`).join("")}</div>`).join("") +
  `<div><h4>Help</h4><a href="#">Shipping &amp; delivery</a><a href="#">Returns</a><a href="#">Track my order</a><a href="tel:+447532711712">Contact us</a></div>`;

const marq = CATEGORIES.flatMap((c) => c.subs);
$(".marquee__track").innerHTML = [...marq, ...marq].map((s) => `<a href="#shop" tabindex="-1">${s}</a>`).join("");

/* =====================================================================
   Category board: tabs auto-cycle like the reference's app panel
   ===================================================================== */
const TAB_MS = 4200;
let tabIndex = 0, tabTimer = null, boardVisible = false;
const tabsEl = $(".tabs");
tabsEl.style.setProperty("--tab-ms", TAB_MS + "ms");
tabsEl.innerHTML = CATEGORIES.map((c, i) => `<button class="tab" role="tab" data-tab="${i}">${c.name}<span class="tab__bar"></span></button>`).join("");

function fanLayout(n) {
  return Array.from({ length: n }, (_, i) => {
    const t = n === 1 ? 0 : i / (n - 1) - 0.5;            // -0.5 .. 0.5
    return { x: t * (innerWidth < 760 ? 190 : 300), y: Math.abs(t) * 40, r: t * 26 };
  });
}
function showTab(i) {
  tabIndex = (i + CATEGORIES.length) % CATEGORIES.length;
  const c = CATEGORIES[tabIndex];
  $$(".tab").forEach((t, j) => { t.classList.toggle("is-active", j === tabIndex); t.setAttribute("aria-selected", j === tabIndex); });
  // restart the progress bar
  const bar = $(".tab.is-active .tab__bar"); bar.style.animation = "none"; void bar.offsetWidth; bar.style.animation = "";
  $(".board__side-title").textContent = c.name;
  $(".board__subs").innerHTML = c.subs.map((s, k) => `<li><a href="#shop" style="--i:${k}">${s}</a></li>`).join("");
  $(".board__count").textContent = c.count || "";
  const items = c.imgs ? c.imgs.map((n) => `<img src="${img(n)}" alt="" loading="lazy">`) : c.tiles.map((t) => t);
  const pos = fanLayout(items.length);
  $(".fan").innerHTML = items.map((html, k) => `
    <div class="fan__card${c.imgs ? "" : " fan__card--tile"}" style="--i:${k};--x:${pos[k].x}px;--y:${pos[k].y}px;--r:${pos[k].r}deg">${html}</div>`).join("");
}
function startTabs() {
  clearInterval(tabTimer);
  if (reduceMotion) return;
  tabTimer = setInterval(() => boardVisible && showTab(tabIndex + 1), TAB_MS);
}
tabsEl.addEventListener("click", (e) => {
  const t = e.target.closest("[data-tab]"); if (!t) return;
  showTab(+t.dataset.tab); startTabs();
});
$(".board").addEventListener("mouseenter", () => { clearInterval(tabTimer); tabsEl.classList.add("is-paused"); });
$(".board").addEventListener("mouseleave", () => { tabsEl.classList.remove("is-paused"); showTab(tabIndex); startTabs(); });
showTab(0); startTabs();

/* =====================================================================
   Products
   ===================================================================== */
const heartSvg = `<svg viewBox="0 0 24 24" width="20" height="20"><path d="M12 20s-7-4.4-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 10c0 5.6-7 10-7 10Z" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/></svg>`;
const cartSvg = `<svg viewBox="0 0 24 24" width="20" height="20"><path d="M3 4h2l2.2 10.2a1.5 1.5 0 0 0 1.5 1.2h8.6a1.5 1.5 0 0 0 1.5-1.1L21 8H6.2" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/><circle cx="9.5" cy="19.5" r="1.4" fill="currentColor"/><circle cx="17" cy="19.5" r="1.4" fill="currentColor"/><path d="M12 9.5v3M10.5 11h3" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/></svg>`;
const priceHtml = (p) => `<p class="price">${p.was ? `<s>${gbp(p.was)}</s>` : ""}${gbp(p.price)}</p>`;

$$("[data-list]").forEach((grid) => {
  grid.innerHTML = PRODUCTS.filter((p) => p.list === grid.dataset.list).map((p, i) => `
    <article class="card" style="--i:${i}">
      <div class="card__media">
        <img src="${img(p.img)}" alt="${p.name}" loading="lazy">
        ${p.was ? `<span class="badge">-${off(p)}%</span>` : ""}
        <div class="pill">
          <button data-add="${p.id}" aria-label="Add ${p.name} to bag">${cartSvg}</button>
          <button data-wish="${p.id}" aria-label="Add ${p.name} to wishlist" aria-pressed="false">${heartSvg}</button>
        </div>
      </div>
      <h3 class="card__name">${p.name}</h3>
      <p class="card__cat">${p.cat}</p>
      ${priceHtml(p)}
    </article>`).join("");
});

/* =====================================================================
   Reviews carousel
   ===================================================================== */
let reviewIndex = 0, reviewTimer;
$(".reviews__stage").innerHTML = REVIEWS.map((r) => `
  <figure class="review">
    <span class="review__mark" aria-hidden="true">”</span>
    <blockquote>${r.text}</blockquote>
    <figcaption><b>${r.name}</b> - ${r.place}</figcaption>
  </figure>`).join("");
$(".reviews__dots").innerHTML = REVIEWS.map((_, i) => `<button aria-label="Show review ${i + 1}" data-dot="${i}"></button>`).join("");
function showReview(i) {
  reviewIndex = (i + REVIEWS.length) % REVIEWS.length;
  $$(".review").forEach((r, j) => r.classList.toggle("is-active", j === reviewIndex));
  $$("[data-dot]").forEach((d, j) => d.classList.toggle("is-active", j === reviewIndex));
  clearTimeout(reviewTimer);
  if (!reduceMotion) reviewTimer = setTimeout(() => showReview(reviewIndex + 1), 6500);
}
$(".reviews").addEventListener("click", (e) => {
  const b = e.target.closest("[data-review],[data-dot]"); if (!b) return;
  showReview(b.dataset.dot !== undefined ? +b.dataset.dot : reviewIndex + +b.dataset.review);
});
showReview(0);

/* =====================================================================
   Search (real filtering + self-typing demo like the reference)
   ===================================================================== */
const qInput = $("#q");
const box = $(".search__box");
const caret = $(".caret");
const STOP = new Set(["a", "an", "the", "for", "of", "to", "and", "with", "my", "in", "on"]);

function searchIndex() {
  const cats = CATEGORIES.flatMap((c) => c.subs.map((s) => ({ kind: "cat", name: s, cat: c.name, img: c.imgs ? c.imgs[0] : null, tags: `${s} ${c.name}` })));
  cats.find((c) => c.name === "Fascinators & Hats").tags += " fascinator fascinators hat hats wedding occasion races gold yellow pillbox";
  cats.find((c) => c.name === "Feathers & Trimmings").tags += " feather feathers hat making";
  return [...PRODUCTS.map((p) => ({ ...p, kind: "product" })), ...cats];
}
const INDEX = searchIndex();

function runSearch(q) {
  const words = q.toLowerCase().split(/[^a-z0-9]+/).filter((w) => w && !STOP.has(w));
  const hint = $(".search__hint"), list = $(".search__results");
  if (!words.length) { hint.textContent = ""; list.innerHTML = ""; return; }
  const scored = INDEX.map((it) => {
    const hay = `${it.name} ${it.cat} ${it.tags}`.toLowerCase();
    const score = words.reduce((s, w) => s + (hay.includes(w) ? (w.length > 3 ? 2 : 1) : 0), 0) + (it.kind === "cat" ? 0.5 : 0);
    return { it, score };
  }).filter((r) => r.score >= 2).sort((a, b) => b.score - a.score).slice(0, 4);
  hint.innerHTML = scored.length ? `Find <b>“${q}”</b>` : `No exact match for “${q}”. Try <b>fascinator</b>, <b>feathers</b> or <b>closure</b>.`;
  list.innerHTML = scored.map(({ it }, i) => `
    <li><a class="result" href="#shop" style="--i:${i}">
      <span class="result__img">${it.img ? `<img src="${img(it.img)}" alt="">` : ""}</span>
      <span><span class="result__name">${it.name}</span><br><span class="result__cat">${it.kind === "cat" ? "Category · " + it.cat : it.cat}</span></span>
      <span class="result__price">${it.kind === "product" ? gbp(it.price) : "Shop →"}</span>
    </a></li>`).join("");
}

// measure text to place the fake caret during the typing demo
const ctx = document.createElement("canvas").getContext("2d");
function placeCaret() {
  const cs = getComputedStyle(qInput);
  ctx.font = `${cs.fontSize} ${cs.fontFamily}`;
  caret.style.left = qInput.offsetLeft + ctx.measureText(qInput.value).width + 2 + "px";
}

let demoOn = false, demoStop = false;
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
async function typingDemo() {
  if (demoOn || demoStop || reduceMotion) return;
  demoOn = true; box.classList.add("is-auto");
  for (let k = 0; !demoStop; k = (k + 1) % SEARCH_DEMO.length) {
    const text = SEARCH_DEMO[k];
    for (let i = 1; i <= text.length && !demoStop; i++) {
      qInput.value = text.slice(0, i); placeCaret();
      if (i % 3 === 0 || i === text.length) runSearch(qInput.value);
      await wait(55 + Math.random() * 60);
    }
    await wait(2600);
    for (let i = text.length; i >= 0 && !demoStop; i--) { qInput.value = text.slice(0, i); placeCaret(); await wait(18); }
    if (!demoStop) { runSearch(""); await wait(400); }
  }
  box.classList.remove("is-auto"); demoOn = false;
}
function stopDemo() { demoStop = true; box.classList.remove("is-auto"); }
qInput.addEventListener("focus", () => { if (!demoStop) { stopDemo(); qInput.value = ""; runSearch(""); } });
qInput.addEventListener("input", () => runSearch(qInput.value.trim()));
$("[data-drawer-search]").addEventListener("keydown", (e) => {
  if (e.key !== "Enter") return;
  stopDemo(); qInput.value = e.target.value; runSearch(qInput.value.trim()); closeAll();
  $("#search").scrollIntoView({ behavior: "smooth" });
});

/* =====================================================================
   Bag + wishlist
   ===================================================================== */
const KEY = "exoc-bag";
let bag = [];
try { bag = JSON.parse(localStorage.getItem(KEY)) || []; } catch { bag = []; }
bag = bag.filter((l) => PRODUCTS.some((p) => p.id === l.id));
const findP = (id) => PRODUCTS.find((p) => p.id === id);

function renderBag() {
  const count = bag.reduce((n, l) => n + l.qty, 0);
  $(".bag-count").textContent = count;
  $(".bag__items").innerHTML = bag.length ? bag.map((l) => {
    const p = findP(l.id);
    return `<li class="line">
      <img src="${img(p.img)}" alt="">
      <div><p class="line__name">${p.name}</p>
        <div class="qty"><button data-dec="${p.id}" aria-label="Decrease">−</button><span>${l.qty}</span><button data-inc="${p.id}" aria-label="Increase">+</button></div></div>
      <div class="line__right"><span>${gbp(p.price * l.qty)}</span><button class="line__remove" data-remove="${p.id}">Remove</button></div>
    </li>`;
  }).join("") : `<li class="bag__empty">Your bag is empty.</li>`;
  $(".subtotal").textContent = gbp(bag.reduce((s, l) => s + findP(l.id).price * l.qty, 0));
  try { localStorage.setItem(KEY, JSON.stringify(bag)); } catch {}
}

function toast(msg) {
  const t = $(".toast"); t.textContent = msg; t.classList.add("is-visible");
  clearTimeout(toast.t); toast.t = setTimeout(() => t.classList.remove("is-visible"), 2400);
}

document.addEventListener("click", (e) => {
  const b = e.target.closest("button"); if (!b) return;
  const d = b.dataset;
  if (d.add) {
    const l = bag.find((x) => x.id === d.add); l ? l.qty++ : bag.push({ id: d.add, qty: 1 });
    renderBag(); toast(`${findP(d.add).name} added to bag`);
    const c = $(".bag-count"); c.classList.remove("bump"); void c.offsetWidth; c.classList.add("bump"); setTimeout(() => c.classList.remove("bump"), 350);
  }
  if (d.wish) { const on = b.classList.toggle("is-on"); b.setAttribute("aria-pressed", on); toast(on ? "Saved to wishlist" : "Removed from wishlist"); }
  if (d.inc) { bag.find((x) => x.id === d.inc).qty++; renderBag(); }
  if (d.dec) { const l = bag.find((x) => x.id === d.dec); if (--l.qty <= 0) bag = bag.filter((x) => x !== l); renderBag(); }
  if (d.remove) { bag = bag.filter((x) => x.id !== d.remove); renderBag(); }
});

/* ---------- Drawers ---------- */
const overlay = $(".overlay");
let lastFocus = null;
function openDrawer(el) {
  lastFocus = document.activeElement;
  overlay.hidden = false; requestAnimationFrame(() => overlay.classList.add("is-visible"));
  el.classList.add("is-open"); el.setAttribute("aria-hidden", "false");
  document.body.classList.add("no-scroll");
  $(".menu-btn").setAttribute("aria-expanded", el.id === "drawer-menu");
  setTimeout(() => $("[data-close]", el).focus(), 50);
}
function closeAll() {
  $$(".drawer").forEach((d) => { d.classList.remove("is-open"); d.setAttribute("aria-hidden", "true"); });
  overlay.classList.remove("is-visible"); document.body.classList.remove("no-scroll");
  $(".menu-btn").setAttribute("aria-expanded", "false");
  setTimeout(() => (overlay.hidden = true), 350);
  lastFocus && lastFocus.focus && lastFocus.focus();
}
$(".menu-btn").addEventListener("click", () => openDrawer($("#drawer-menu")));
$(".bag-btn").addEventListener("click", () => openDrawer($("#drawer-bag")));
$$("[data-close]").forEach((b) => b.addEventListener("click", closeAll));
overlay.addEventListener("click", closeAll);
$$("#drawer-menu a").forEach((a) => a.addEventListener("click", closeAll));
document.addEventListener("keydown", (e) => e.key === "Escape" && closeAll());
$(".to-top").addEventListener("click", () => scrollTo({ top: 0, behavior: reduceMotion ? "auto" : "smooth" }));

/* =====================================================================
   Scroll-driven motion
   ===================================================================== */
const sky = $(".sky"), skyCopy = $(".sky__copy");
const boardWrap = $(".board-wrap"), boardEl = $(".board");
const giant = $(".giant");

function sceneProgress(el, stickyH) {
  const r = el.getBoundingClientRect();
  return clamp01(-r.top / Math.max(1, r.height - stickyH));
}

function onScroll() {
  const vh = innerHeight;
  if (reduceMotion) {
    sky.style.cssText = "--a:1;--b:1;--c:1"; boardWrap.style.setProperty("--e", 1); giant.style.setProperty("--g", .5);
  } else {
    // 1. Hero: script swings upright (a) → lifts & model rises (b) → copy lands (c)
    const headerH = $(".header").offsetHeight;
    const p = sceneProgress(sky, vh - headerH);
    const a = clamp01(p / 0.3), b = clamp01((p - 0.25) / 0.35), c = clamp01((p - 0.6) / 0.3);
    sky.style.setProperty("--a", a.toFixed(4));
    sky.style.setProperty("--b", b.toFixed(4));
    sky.style.setProperty("--c", c.toFixed(4));
    skyCopy.classList.toggle("is-live", c > 0.5);

    // 2. Board tilts up into place as it enters
    const br = boardEl.getBoundingClientRect();
    boardWrap.style.setProperty("--e", clamp01((vh - br.top) / (vh * 0.7)).toFixed(4));
    boardVisible = br.top < vh && br.bottom > 0;

    // 4. Giant type rises through the viewport
    const g = sceneProgress(giant, vh), lines = $(".giant__lines");
    const start = vh * 0.55, end = -(lines.offsetHeight - vh * 0.45);   // text always on screen
    giant.style.setProperty("--g", g.toFixed(4));
    lines.style.setProperty("--ty", (start + (end - start) * g).toFixed(1) + "px");
  }
  $(".whatsapp").classList.toggle("is-compact", scrollY > 500);
  $(".to-top").classList.toggle("is-visible", scrollY > 900);
}
let ticking = false;
addEventListener("scroll", () => { if (!ticking) { ticking = true; requestAnimationFrame(() => { onScroll(); ticking = false; }); } }, { passive: true });
addEventListener("resize", () => { onScroll(); showTab(tabIndex); });

/* Reveal on enter + start search demo when visible */
const io = new IntersectionObserver((entries) => entries.forEach((en) => {
  if (!en.isIntersecting) return;
  en.target.classList.add("is-in");
  if (en.target === box) typingDemo();
  io.unobserve(en.target);
}), { threshold: 0.2 });
$$(".reveal, .card").forEach((el) => io.observe(el));

/* ---------- Init ---------- */
$("#year").textContent = new Date().getFullYear();
renderBag();
onScroll();
