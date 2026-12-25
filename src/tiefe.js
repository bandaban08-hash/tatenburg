// 3D-Effekt des Dioramas: Neigung, Finger oder Maus verschieben die Papierebenen gegeneinander.
// Gesetzt werden nur --nx und --ny (-1 bis 1) auf #view. Wie weit sich eine Ebene bewegt, steht als --d in art.js.
const ruhig = matchMedia('(prefers-reduced-motion:reduce)'), klemm = v => Math.max(-1, Math.min(1, v));
let el, ziel = [0, 0], ist = [0, 0], rahmen = 0, wach = 0, mitte = null;
export const fragt = () => typeof DeviceOrientationEvent !== 'undefined' && typeof DeviceOrientationEvent.requestPermission === 'function';

function bild(t) {
  rahmen = 0;
  if (!el.querySelector('.scene') || document.hidden || ruhig.matches) return;
  // Ohne Eingabe schwingt das Diorama kurz von selbst und kommt dann zur Ruhe (schont den Akku).
  const rest = Math.min(1, Math.max(0, (wach - t) / 3000)), frei = t > eingabe + 1500;
  if (frei) ziel = [Math.sin(t / 1900) * .55 * rest, Math.sin(t / 2700) * .4 * rest];
  ist = ist.map((v, i) => v + (ziel[i] - v) * .09);
  el.style.setProperty('--nx', ist[0].toFixed(3)); el.style.setProperty('--ny', ist[1].toFixed(3));
  if (rest || Math.abs(ist[0] - ziel[0]) + Math.abs(ist[1] - ziel[1]) > .004) rahmen = requestAnimationFrame(bild);
}
let eingabe = -1e9;
const los = () => { rahmen ||= requestAnimationFrame(bild); };
export function schwingen() { wach = performance.now() + 9000; los(); }
function setze(x, y) { eingabe = performance.now(); wach = Math.max(wach, eingabe + 5000); ziel = [klemm(x), klemm(y)]; los(); }

function neigung(e) {
  if (e.gamma == null) return;
  mitte ??= [e.gamma, e.beta];
  // Die Ruhelage wandert langsam mit, damit jede Haltung des Handys irgendwann "gerade" ist.
  mitte = [mitte[0] + (e.gamma - mitte[0]) * .008, mitte[1] + (e.beta - mitte[1]) * .008];
  const x = (e.gamma - mitte[0]) / 16, y = (e.beta - mitte[1]) / 16;
  if (Math.hypot(x - ziel[0], y - ziel[1]) > .02) setze(x, y);
}
export async function neigen() { // muss auf dem iPhone direkt aus einem Tippen heraus aufgerufen werden
  try { if (fragt() && await DeviceOrientationEvent.requestPermission() !== 'granted') return false; } catch { return false; }
  removeEventListener('deviceorientation', neigung); addEventListener('deviceorientation', neigung); return true;
}
export function start(view) {
  el = view;
  el.addEventListener('pointermove', e => { const r = el.querySelector('.scene')?.getBoundingClientRect(); if (r) setze((e.clientX - r.left) / r.width * 2 - 1, (e.clientY - r.top) / r.height * 2 - 1); });
  document.addEventListener('visibilitychange', () => { if (!document.hidden) { mitte = null; schwingen(); } });
  if (!fragt()) neigen();
}
