// Paste into the browser console on the page you are checking.
(() => {
  const vw = document.documentElement.clientWidth;
  const q = (s) => [...document.querySelectorAll(s)];
  const name = (e) => e.tagName.toLowerCase() + (e.id ? '#' + e.id : '') + (e.classList[0] ? '.' + e.classList[0] : '');
  return {
    width: vw,
    overflowPx: document.documentElement.scrollWidth - vw,
    widest: (document.documentElement.scrollWidth > vw ? q('body *') : []).filter((e) => e.getBoundingClientRect().right > vw + 1).slice(0, 5).map(name),
    h1: q('h1').length,
    brokenImages: q('img').filter((i) => i.complete && i.naturalWidth === 0).map((i) => i.currentSrc || i.src).slice(0, 5),
    missingAlt: q('img:not([alt])').length,
    emptySections: q('main section, .shopify-section').filter((s) => s.offsetParent && !s.textContent.trim() && !s.querySelector('img,video,canvas,svg,iframe')).map(name),
    unlabelledButtons: q('button').filter((b) => !b.textContent.trim() && !b.getAttribute('aria-label')).map(name).slice(0, 5),
    deadLinks: q('a').filter((a) => ['', '#'].includes(a.getAttribute('href') ?? '')).length,
  };
})();
