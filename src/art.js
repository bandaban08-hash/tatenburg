// Bilder im Papiertheater-Stil. Gezeichnet werden sie von tools/papier.py.
import { lookOf } from './game.js';
import { BUILDINGS } from './data.js';
const img = (n, cls) => `<img src="bilder/${n}.webp" class="${cls}" alt="" decoding="sync" draggable="false">`;
export const icon = (n, cls = 'i') => img(`i-${n}`, cls);
export const big = n => icon(n, 'hero');
export const buildingArt = (id, lv) => img(`${id}-${lookOf(id, lv)}`, 'pic');
export const monster = i => img(`gegner-${i + 1}`, 'mon');
export const hero = id => img(`held-${id}`, 'hero');

const NAV = {
  burg: '<path d="M3 21V6h3v3h3V4h6v5h3V6h3v15z" fill="currentColor"/><path d="M10 21v-5a2 2 0 014 0v5z" fill="var(--hole)"/>',
  karte: '<path d="M2 6l6-3 8 3 6-3v15l-6 3-8-3-6 3z" fill="currentColor"/><path d="M8 5v11M16 8v11" stroke="var(--hole)" stroke-width="1.8"/>',
  shop: '<path d="M4 8h16l-1.5 14h-13z" fill="currentColor"/><path d="M8 10V6a4 4 0 018 0v4" fill="none" stroke="currentColor" stroke-width="2.2"/>',
  taten: '<path d="M12 21C3 14 2 10 3 7c1.500-4 7-4 9 0 2-4 7.500-4 9 0 1 3 0 7-9 14z" fill="currentColor"/>',
};
export const navIcon = n => `<svg viewBox="0 0 24 24" class="i" aria-hidden="true">${NAV[n]}</svg>`;

// Fußpunkt jedes Gebäudes auf dem 390 x 560 großen Szenenbild
const SPOTS = { burg: [198, 284], mine: [72, 330], halle: [318, 326], wald: [72, 432], kaserne: [318, 432], hof: [112, 526] };
export const scene = (lv, building) => `<div class="scene">${Object.entries(SPOTS).map(([id, [x, y]]) =>
  `<button class="b b-${id}" data-a="bau" data-v="${id}" style="--x:${x};--y:${y}" aria-label="${BUILDINGS[id].name}, Stufe ${lv[id]}${building === id ? ', im Bau' : ''}">${buildingArt(id, lv[id])}${building === id ? img('geruest', 'pic') : ''}<span>${BUILDINGS[id].name} ${lv[id]}</span></button>`).join('')}</div>`;
