import test from 'node:test';
import assert from 'node:assert/strict';
import { makeTower, enter, preview } from '../src/turm.js';
import * as G from '../src/game.js';
const T = new Date(2026, 5, 10, 9).getTime();
// zählt per Durchprobieren, ob es Lösungen und Fallen gibt
function explore(g) {
  let win = false, lose = false; const seen = new Set();
  (function go(x) {
    if (x.over) { if (x.over === 'win') win = true; else lose = true; return; }
    const k = x.hero + '|' + x.at + '|' + x.towers.flat().map(r => +r.done).join(''); if (seen.has(k)) return; seen.add(k);
    x.towers[x.at].forEach((r, i) => { if (!r.done) go(enter(x, i)); });
  })(g); return { win, lose };
}
test('jeder Turm ist lösbar, ab Runde 2 kann man falsch abbiegen', () => {
  for (let l = 1; l <= 150; l++) { const r = explore(makeTower(l)); assert.ok(r.win, 'lösbar ' + l); if (l > 1) assert.ok(r.lose, 'Falle ' + l); }
});
test('gleiche Runde, gleicher Turm; Zahlen bleiben lesbar', () => {
  assert.deepEqual(makeTower(7), makeTower(7));
  for (let l = 1; l <= 300; l++) for (const r of makeTower(l).towers.flat()) assert.ok(Number.isInteger(r.n) && r.n > 0 && r.n < 100000);
});
test('Regeln: Kleinere schlucken, Gleichstarke und Größere nicht', () => {
  const g = { hero: 10, at: 0, over: null, towers: [[{ t: 'foe', n: 9 }, { t: 'foe', n: 10 }, { t: 'x', n: 2 }, { t: '-', n: 4 }]] };
  assert.equal(enter(g, 0).hero, 19); assert.equal(enter(g, 1).over, 'lose'); assert.equal(enter(g, 2).hero, 20); assert.equal(enter(g, 3).hero, 6);
  assert.equal(g.hero, 10); assert.equal(preview(g.towers[0][3]), '−4');
  const e = enter(g, 0); assert.equal(enter(e, 0), e);
});
test('Beute für drei Siege am Tag, danach nur zum Spaß', () => {
  const s = G.newGame(T), g = s.res.gold;
  for (let i = 0; i < 3; i++) assert.ok(G.winTower(s, T).loot);
  assert.ok(s.res.gold > g); const h = s.res.gold;
  assert.equal(G.winTower(s, T).loot, null); assert.equal(s.res.gold, h); assert.equal(s.turm.level, 5);
  assert.ok(G.winTower(s, T + 864e5).loot);
  assert.deepEqual(G.load(JSON.stringify(s), T).turm, s.turm);
  assert.equal(G.load('{"v":1}', T).turm.level, 1);
});
