# Stage 3: Mockup

Static HTML, CSS and vanilla JS with no build step, so it ports cleanly into Liquid.

## Structure
```
mockup/
  index.html  shop.html  product.html  care.html  ...
  styles.css  core.js  shell.js  home.js  shop.js  product.js
  data.js     # real catalogue, same shape the theme will output later
```
Get real data where allowed (a Shopify store exposes `/products.json?limit=250&page=1` publicly). Define one product object shape now; the theme must output the same shape, so the scripts move over unchanged.

## Required pages and states
Home, collection with filters and sort, product with variants, cart drawer, search, mobile menu, care/contact, empty states, 404.

## Quality rules
- Mobile first; check 320 to 1440px; no horizontal scroll; tap targets 44px or more.
- Show photos at their own proportions unless the brief says to crop.
- One H1 per page, labelled controls, visible focus, keyboard-usable drawers.
- **No empty blocks.** When a preference or filter removes products, hide the whole section, and never leave an offset rail half full.
- A header that shrinks on scroll becomes one row and keeps navigation, search, account and cart.
- Every text and image the client will want to change is listed for theme settings.

Run [qa.md](qa.md) before showing it.
