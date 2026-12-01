# Exoc Fashion — exocfashion.com redesign

A modern, scroll-animated redesign of exocfashion.com. Plain HTML/CSS/JS with no build step.
The motion design follows the reference video: a cloud-sky backdrop, a 3D script logo that swings
upright as you scroll, an app-style category panel that tilts into place, giant type that moves with
the scroll, and a search box that types by itself.

## Run locally
    python3 -m http.server 8000 --directory exocfashion-site
Then open http://localhost:8000.

## Page sections
1. **Sky hero**: the glossy "Exoc" script draws itself, swings upright and lifts away as you scroll. The fascinator model rises up, then the headline appears.
2. **Category board**: a browser-style panel that tilts up into view. Its tabs (Millinery / Beauty / Apparel / Footwear) cycle on their own and fan out photos.
3. **Marquee** of sub-categories.
4. **Giant type**: "Be classic. Be exotic. Be you." rises through a maroon section as you scroll.
5. **Search**: types demo queries by itself; visitors can type their own and get live results.
6. **New Arrivals / Best Sellers**: discount badges, add-to-bag and wishlist buttons.
7. **Customer reviews** carousel, then the **Exoc difference** section, then the footer.
8. Floating WhatsApp button ("Talk To Exoc"), back-to-top button, bag drawer, and mobile menu with dropdown categories.

## Editing
- **Products, categories, reviews**: the data arrays at the top of `main.js`.
- **Prices marked `TODO`** were not visible in the screenshots. Confirm them before launch.
- **Images**: in `images/`, cropped from phone screenshots. Swap in the original high-resolution product photos (same filenames) for best quality.
- **Colours and fonts**: CSS variables at the top of `styles.css`.

## Not connected yet
Checkout, wishlist and product pages are front-end only. To go live, port these templates into the
current store platform (e.g. WooCommerce or Shopify) so cart, payments and stock stay real.
