# EXOC — exocfashion.com

A modern, responsive storefront. Plain HTML/CSS/JS with no build step.

## Run locally
Open `index.html` in a browser, or serve the folder:

    python3 -m http.server 8000 --directory exocfashion-site

## Customise
- **Products**: edit the `PRODUCTS` array at the top of `main.js` (name, colour, price, category, tag).
- **Photos**: put images in `images/` and add `image: "images/coat.jpg"` (plus optional `imageAlt` for the hover swap) to a product. Until then, abstract colour-block placeholders are shown.
- **Copy**: the hero, lookbook, story and footer text in `index.html` is placeholder brand copy.
- **Colours and fonts**: CSS variables in `:root` at the top of `styles.css`.

## Not wired up yet
Checkout, account, newsletter signup (validates input only) and the footer links are front-end only. Connect them to Shopify, Stripe, or your email provider.
