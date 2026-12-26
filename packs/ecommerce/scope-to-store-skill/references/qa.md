# QA checklist (run on mockup and theme)

Paste `scripts/audit.js` into the browser console on each page.

- [ ] Widths 320, 390, 768, 1280, 1440: no horizontal overflow, nothing overlaps
- [ ] `shopify theme check` has no errors (theme stage)
- [ ] One H1, no broken images, no console errors
- [ ] Menu, search, filters, sort, variants, cart add/change/remove all work
- [ ] Every internal link resolves
- [ ] Preference + filter combinations leave no empty or half-filled blocks
- [ ] Scroll: header states correct both directions
- [ ] Keyboard focus visible, drawers close with Escape, reduced motion respected
- [ ] No placeholder text or invented data visible
- [ ] No secrets in the repo (`git ls-files` shows no `.env`)

Ask before opening or automating a browser. State anything not tested.
