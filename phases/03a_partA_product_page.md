# Phase 3A: Product page template + offer banner (choose A OR C)
Folder: `partA_product_page/`. Plain HTML/CSS/JS, no build step.
- `index.html` + `style.css` + `app.js`. Load product via `?product=classic-cold-brew` -> fetch `data/<slug>.json`.
- `data/classic-cold-brew.json`: title "Daily Brew Classic Cold Brew, 200 ml × 6 pack", price 540, mrp 600 (show % off computed in JS), 3 benefits, ingredients, how to serve, 4 FAQs (accordion), reviews block (avg rating, 3–4 reviews).
- `data/hazelnut-cold-brew.json`: second product to prove reusability. No product text hard-coded in HTML.
- `config/offer.json`: {"text","code","start","end"}; JS hides banner when now is outside range. Test with a past, current and future date (add `?now=2026-12-20` override for testing).
- Mobile-first CSS, verified at 375 px (sticky buy bar optional). Accessible: alt text, semantic tags, FAQ via <details>.
- README section: how to run (`python -m http.server`), screenshots at 375 px, and bonus: safe release plan (preview/staging theme, test checklist, feature flag on banner, rollback = revert commit / republish previous theme).
STOP and report.
