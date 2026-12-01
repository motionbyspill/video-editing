/* EXOC storefront — products, filtering, bag, newsletter.
   To use real photos, add `image: "images/your-photo.jpg"` (and optionally
   `imageAlt: "images/second-photo.jpg"` for the hover swap) to a product. */

const PRODUCTS = [
  { id: "p1", name: "Sculpted Wool Coat",     colour: "Terracotta", price: 420, cat: "women",       art: "clay",  alt: "ember", tag: "New",  swatches: ["#b5532f", "#1a1a1a"] },
  { id: "p2", name: "Relaxed Pleat Trouser",  colour: "Bone",       price: 165, cat: "men",         art: "ink",   alt: "sand",  swatches: ["#d8d2c8", "#30342a"] },
  { id: "p3", name: "Leather Day Bag",        colour: "Olive",      price: 240, cat: "accessories", art: "moss",  alt: "clay",  bag: true, tag: "Limited" },
  { id: "p4", name: "Fluid Satin Slip",       colour: "Oxblood",    price: 190, was: 240, cat: "women", art: "rose",  alt: "ember", tag: "Sale", swatches: ["#5b1e26", "#f8f4ee"] },
  { id: "p5", name: "Boxy Merino Knit",       colour: "Ecru",       price: 140, cat: "women",       art: "sand",  alt: "clay",  swatches: ["#f1e9dd", "#25384a", "#b5532f"] },
  { id: "p6", name: "Field Overshirt",        colour: "Midnight",   price: 210, cat: "men",         art: "sky",   alt: "ink",   tag: "New", swatches: ["#25384a", "#30342a"] },
  { id: "p7", name: "Structured Tote",        colour: "Black",      price: 280, cat: "accessories", art: "bone",  alt: "ink",   bag: true },
  { id: "p8", name: "Tailored Blazer",        colour: "Graphite",   price: 360, cat: "men",         art: "bone",  alt: "sky",   swatches: ["#1a1a1a", "#d8d2c8"] },
];

const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const money = (n) => "$" + n.toLocaleString("en-US");

/* ---------- Media helper ---------- */
function media(p, which = "main") {
  const src = which === "alt" ? p.imageAlt : p.image;
  if (src) return `<img src="${src}" alt="${p.name} in ${p.colour}" loading="lazy"${which === "alt" ? ' class="art--alt"' : ""}>`;
  const art = which === "alt" ? p.alt : p.art;
  return `<span class="art art--${art}${p.bag ? " art--bag" : ""}${which === "alt" ? " art--alt" : ""}" role="img" aria-label="${p.name}"></span>`;
}

/* ---------- Product grid ---------- */
const grid = $("#product-grid");
function renderGrid(filter = "all") {
  const list = PRODUCTS.filter((p) => filter === "all" || p.cat === filter);
  grid.innerHTML = list
    .map(
      (p, i) => `
    <article class="card" style="animation-delay:${i * 60}ms">
      <div class="card__media">
        ${media(p)}
        ${p.imageAlt || p.alt ? media(p, "alt") : ""}
        ${p.tag ? `<span class="card__tag${p.tag === "Sale" ? " card__tag--sale" : ""}">${p.tag}</span>` : ""}
        <button class="card__add" data-add="${p.id}">Add to bag</button>
      </div>
      <div class="card__meta">
        <div>
          <h3 class="card__name">${p.name}</h3>
          <p class="card__colour">${p.colour}</p>
        </div>
        <p class="card__price">${p.was ? `<s>${money(p.was)}</s>` : ""}${money(p.price)}</p>
      </div>
      ${p.swatches ? `<div class="swatches" aria-label="Available colours">${p.swatches.map((c) => `<i style="background:${c}"></i>`).join("")}</div>` : ""}
    </article>`
    )
    .join("");
}

function setFilter(filter) {
  $$(".chip").forEach((c) => {
    const on = c.dataset.filter === filter;
    c.classList.toggle("is-active", on);
    c.setAttribute("aria-selected", on);
  });
  renderGrid(filter);
}
$$(".chip").forEach((c) => c.addEventListener("click", () => setFilter(c.dataset.filter)));
$$("[data-filter-link]").forEach((a) => a.addEventListener("click", () => setFilter(a.dataset.filterLink)));

/* ---------- Bag ---------- */
const STORE_KEY = "exoc-bag";
let bag = [];
try { bag = JSON.parse(localStorage.getItem(STORE_KEY)) || []; } catch { bag = []; }
const save = () => { try { localStorage.setItem(STORE_KEY, JSON.stringify(bag)); } catch {} };

const drawer = $(".drawer");
const overlay = $(".overlay");
const countEl = $(".bag-count");

function renderBag() {
  const count = bag.reduce((n, l) => n + l.qty, 0);
  countEl.textContent = count;
  const items = $(".drawer__items");
  if (!bag.length) {
    items.innerHTML = `<li class="drawer__empty">Your bag is empty.</li>`;
  } else {
    items.innerHTML = bag
      .map((l) => {
        const p = PRODUCTS.find((x) => x.id === l.id);
        return `
        <li class="line">
          <div class="line__thumb">${media(p)}</div>
          <div>
            <p class="line__name">${p.name}</p>
            <p class="line__sub">${p.colour}</p>
            <div class="qty">
              <button data-dec="${p.id}" aria-label="Decrease quantity">−</button>
              <span>${l.qty}</span>
              <button data-inc="${p.id}" aria-label="Increase quantity">+</button>
            </div>
          </div>
          <div class="line__right">
            <span>${money(p.price * l.qty)}</span>
            <button class="line__remove" data-remove="${p.id}">Remove</button>
          </div>
        </li>`;
      })
      .join("");
  }
  const subtotal = bag.reduce((s, l) => s + PRODUCTS.find((p) => p.id === l.id).price * l.qty, 0);
  $(".subtotal").textContent = money(subtotal);
  save();
}

function addToBag(id) {
  const line = bag.find((l) => l.id === id);
  line ? line.qty++ : bag.push({ id, qty: 1 });
  renderBag();
  countEl.classList.remove("bump"); void countEl.offsetWidth; countEl.classList.add("bump");
  setTimeout(() => countEl.classList.remove("bump"), 300);
  toast(`${PRODUCTS.find((p) => p.id === id).name} added to bag`);
}

function openBag() {
  overlay.hidden = false;
  requestAnimationFrame(() => overlay.classList.add("is-visible"));
  drawer.classList.add("is-open");
  drawer.setAttribute("aria-hidden", "false");
  document.body.classList.add("no-scroll");
  $(".drawer__close").focus();
}
function closeBag() {
  overlay.classList.remove("is-visible");
  drawer.classList.remove("is-open");
  drawer.setAttribute("aria-hidden", "true");
  document.body.classList.remove("no-scroll");
  setTimeout(() => (overlay.hidden = true), 350);
}

document.addEventListener("click", (e) => {
  const t = e.target.closest("button");
  if (!t) return;
  if (t.dataset.add) addToBag(t.dataset.add);
  if (t.dataset.inc) { bag.find((l) => l.id === t.dataset.inc).qty++; renderBag(); }
  if (t.dataset.dec) {
    const l = bag.find((x) => x.id === t.dataset.dec);
    if (--l.qty <= 0) bag = bag.filter((x) => x !== l);
    renderBag();
  }
  if (t.dataset.remove) { bag = bag.filter((l) => l.id !== t.dataset.remove); renderBag(); }
});
$(".bag-btn").addEventListener("click", openBag);
$(".drawer__close").addEventListener("click", closeBag);
overlay.addEventListener("click", closeBag);
document.addEventListener("keydown", (e) => { if (e.key === "Escape" && drawer.classList.contains("is-open")) closeBag(); });

/* ---------- Toast ---------- */
let toastTimer;
function toast(msg) {
  const el = $(".toast");
  el.textContent = msg;
  el.classList.add("is-visible");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => el.classList.remove("is-visible"), 2400);
}

/* ---------- Mobile menu ---------- */
const menuBtn = $(".menu-toggle");
const mobileNav = $("#mobile-nav");
menuBtn.addEventListener("click", () => {
  const open = menuBtn.getAttribute("aria-expanded") === "true";
  menuBtn.setAttribute("aria-expanded", !open);
  mobileNav.classList.toggle("is-open", !open);
});
$$("#mobile-nav a").forEach((a) => a.addEventListener("click", () => {
  menuBtn.setAttribute("aria-expanded", "false");
  mobileNav.classList.remove("is-open");
}));

/* ---------- Newsletter ---------- */
$(".newsletter__form").addEventListener("submit", (e) => {
  e.preventDefault();
  const input = $("#email");
  const msg = $(".newsletter__msg");
  const ok = /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(input.value.trim());
  msg.classList.toggle("is-error", !ok);
  msg.textContent = ok ? "You're on the list. Check your inbox for 10% off." : "Please enter a valid email address.";
  if (ok) input.value = "";
});

/* ---------- Reveal on scroll ---------- */
const io = "IntersectionObserver" in window
  ? new IntersectionObserver((entries) => entries.forEach((en) => { if (en.isIntersecting) { en.target.classList.add("is-in"); io.unobserve(en.target); } }), { threshold: 0.15 })
  : null;
$$(".reveal").forEach((el) => (io ? io.observe(el) : el.classList.add("is-in")));

/* ---------- Init ---------- */
$("#year").textContent = new Date().getFullYear();
renderGrid();
renderBag();
