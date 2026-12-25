import test from 'node:test';
import { existsSync } from 'node:fs';
import assert from 'node:assert/strict';
import * as G from '../src/game.js';
import { STAGES, HEROES, BUILDINGS, OFFERS, DEEDS, BODY_LIMIT } from '../src/data.js';

const T = new Date(2026, 5, 10, 9).getTime(), S = 1e3, M = 60 * S, H = 60 * M;
const rich = s => { s.res = { gold: 1e6, holz: 1e6, korn: 1e6 }; return s; };
const deed = (s, offer, id, now = T, note) => {
  const b = G.beginDeed(s, offer, id, now); if (!b.ok) return b;
  return G.finishDeed(s, now + 2 * H, note);
};

test('Vorräte wachsen mit der Zeit, aber nur bis zum Lager', () => {
  const s = G.newGame(T), g = s.res.gold;
  G.tick(s, T + H / 4); assert.ok(s.res.gold > g);
  G.tick(s, T + 1000 * H); assert.equal(s.res.gold, G.capacity(s));
  s.res.gold = 99999; G.tick(s, T + 1001 * H); assert.equal(s.res.gold, 99999);
});
test('zurückgestellte Uhr schadet nicht', () => {
  const s = G.newGame(T), g = s.res.gold;
  G.tick(s, T - 50 * H); assert.equal(s.res.gold, g);
  G.tick(s, T - 49.9 * H); assert.ok(s.res.gold > g);
});
test('zurückgestellte Uhr verlängert einen Bau nicht', () => {
  const s = rich(G.newGame(T)); G.startUpgrade(s, 'mine', T);
  G.tick(s, T - 50 * H); G.tick(s, T - 50 * H + 21 * S); assert.equal(s.lv.mine, 2);
});
test('kleiner Ausbau geht ohne Tat', () => {
  const s = rich(G.newGame(T));
  assert.ok(G.startUpgrade(s, 'mine', T).ok);
  assert.equal(G.startUpgrade(s, 'hof', T).ok, false);
  G.tick(s, T + 21 * S); assert.equal(s.lv.mine, 2); assert.equal(s.build, null);
});
test('Gebäude höchstens eine Stufe über dem Burgfried', () => {
  const s = rich(G.newGame(T)); s.lv.mine = 2;
  assert.equal(G.startUpgrade(s, 'mine', T).why, 'burg');
});
test('Burgfried kostet ein Siegel, und das gibt es nur für eine mittlere Tat', () => {
  const s = rich(G.newGame(T));
  assert.equal(G.startUpgrade(s, 'burg', T).why, 'siegel');
  assert.equal(G.beginDeed(s, 'siegel', 'wasser', T).ok, false);
  assert.ok(deed(s, 'siegel', 'abwasch').ok); assert.equal(s.seals, 1);
  assert.ok(G.startUpgrade(s, 'burg', T + 3 * H).ok); assert.equal(s.seals, 0);
});
test('jeder Ausbau passt ins Lager', () => {
  const s = G.newGame(T);
  for (let b = 1; b <= 6; b++) for (const id in BUILDINGS) {
    s.lv.burg = b; if (id !== 'burg') s.lv[id] = b;
    const u = G.upgradeInfo(s, id);
    if (!u.max) for (const r in u.cost) assert.ok(u.cost[r] <= G.capacity(s), `${id} ${b}`);
  }
});
test('Timer: erst nach Ablauf geschafft, überlebt Schließen', () => {
  let s = G.newGame(T);
  assert.ok(G.beginDeed(s, 'krieger', 'kniebeugen', T).ok);
  assert.equal(G.finishDeed(s, T + 5 * S).why, 'timer');
  s = G.load(JSON.stringify(s), T + 26 * S);
  assert.ok(G.finishDeed(s, T + 26 * S).ok);
  assert.ok(s.army.speer > 0); assert.equal(s.log.length, 1); assert.equal(s.pending, null);
  assert.equal(G.finishDeed(s, T + 27 * S).ok, false);
});
test('zurückgestellte Uhr hängt den Timer nicht auf', () => {
  const s = G.newGame(T); G.beginDeed(s, 'krieger', 'kniebeugen', T);
  G.tick(s, T - H); assert.ok(G.finishDeed(s, T - H + 26 * S).ok);
});
test('Bewegung hat ein Tageslimit, am nächsten Tag geht es weiter', () => {
  const s = G.newGame(T);
  const ids = ['kniebeugen', 'hampel', 'liege'];
  for (let i = 0; i < BODY_LIMIT; i++) assert.ok(deed(s, 'krieger', ids[i % 3]).ok);
  assert.equal(G.deedsFor(s, 'krieger', T + 3 * H).filter(d => d.kind === 'bewegung').length, 0);
  assert.ok(G.deedsFor(s, 'krieger', T + 3 * H).length > 0);
  assert.ok(G.deedsFor(s, 'krieger', T + 24 * H).some(d => d.kind === 'bewegung'));
});
test('Tageslimit zählt auch eigene Bewegungstaten', () => {
  const s = G.newGame(T); G.addDeed(s, { name: 'Seilspringen', kind: 'bewegung', size: 1 });
  const id = s.own[0].id;
  for (let i = 0; i < 3; i++) assert.ok(deed(s, 'krieger', id).ok);
  assert.equal(deed(s, 'krieger', id).ok, false);
});
test('Sanduhr: beendet den Bau; war er schon fertig, gibt es Vorräte', () => {
  const s = rich(G.newGame(T)); s.lv.burg = 5; s.lv.mine = 5;
  assert.equal(G.beginDeed(s, 'sanduhr', 'wasser', T).ok, false);
  G.startUpgrade(s, 'mine', T); G.beginDeed(s, 'sanduhr', 'wasser', T);
  assert.ok(G.finishDeed(s, T + S).ok); assert.equal(s.lv.mine, 6);
  s.lv.hof = 1; G.startUpgrade(s, 'hof', T + S); G.beginDeed(s, 'sanduhr', 'wasser', T + S);
  const g = s.res.gold; const r = G.finishDeed(s, T + H);
  assert.ok(r.ok); assert.ok(s.res.gold > g); assert.equal(r.reward.fallback, true);
});
test('alter Kontakt bringt den angezeigten Helden', () => {
  const s = G.newGame(T);
  assert.equal(G.beginDeed(s, 'held', 'aufgeschoben', T).ok, false);
  const r = deed(s, 'held', 'altkontakt', T, 'Mia <b>');
  assert.equal(r.reward.hero.id, HEROES[0].id); assert.equal(s.heroes[0].from, 'Mia <b>');
  s.heroes = HEROES.map(h => ({ id: h.id })); assert.equal(G.beginDeed(s, 'held', 'altkontakt', T).ok, false);
});
test('ohne Kontakt-Taten gibt es Helden für andere große Taten', () => {
  const s = G.newGame(T); s.off = DEEDS.filter(d => d.kind === 'kontakt').map(d => d.id);
  assert.ok(G.deedsFor(s, 'held', T).length > 0);
  assert.ok(G.deedsFor(s, 'held', T).every(d => d.size === 3));
});
test('Truppen: Kosten und Schlafplätze', () => {
  const s = rich(G.newGame(T)); const room = G.beds(s) - G.armySize(s);
  assert.equal(G.train(s, 'speer', room + 1).ok, false);
  assert.ok(G.train(s, 'speer', room).ok);
  assert.equal(G.train(s, 'speer', 0).ok, false);
  s.army.speer = 0; s.res.gold = 0; assert.equal(G.train(s, 'speer', 1).ok, false);
});
test('Entlassen gibt die Hälfte zurück und macht Platz', () => {
  const s = G.newGame(T), g = s.res.gold;
  assert.equal(G.dismiss(s, 'speer', 9).ok, false);
  assert.ok(G.dismiss(s, 'speer', 8).ok); assert.equal(s.army.speer, 0); assert.equal(s.res.gold, g + 24);
});
test('Schere-Stein-Papier', () => {
  const s = G.newGame(T); s.army = { speer: 20, bogen: 20, reiter: 20 };
  const f = t => G.forecast(s, 0, { [t]: 20 }).attack; // Stufe 1 kämpft wie Reiter
  assert.ok(f('speer') > f('reiter')); assert.ok(f('bogen') < f('reiter'));
});
test('Kampf: Sieg gibt Beute, Niederlage kostet wenig', () => {
  const s = G.newGame(T); s.army = { speer: 20, bogen: 2, reiter: 0 };
  assert.equal(G.fight(s, 1, { speer: 5 }).ok, false);
  assert.equal(G.fight(s, 0, { speer: 99 }).ok, false);
  const l = G.fight(s, 0, { bogen: 2 }); assert.equal(l.win, false); assert.equal(s.stage, 0);
  const g = s.res.gold, w = G.fight(s, 0, { speer: 20 });
  assert.ok(w.win); assert.equal(s.stage, 1); assert.ok(s.res.gold > g); assert.ok(s.army.speer > 0);
});
test('Boss kostet ein Siegel, aber nur bei Sieg', () => {
  const s = G.newGame(T); s.stage = 3; s.army = { speer: 0, bogen: 30, reiter: 0 }; s.lv.kaserne = 5;
  assert.equal(G.fight(s, 3, { bogen: 30 }).why, 'siegel');
  s.seals = 1; assert.equal(G.fight(s, 3, { bogen: 1 }).win, false); assert.equal(s.seals, 1);
  assert.ok(G.fight(s, 3, { bogen: 25 }).win); assert.equal(s.seals, 0);
});
test('Ruhe nach 20 Minuten, zurückgesetzt nach einer Pause', () => {
  const s = G.newGame(T); let n = T;
  for (let i = 0; i < 1201; i++) G.playTick(s, n += S);
  assert.ok(G.needsRest(s)); G.snooze(s); assert.equal(G.needsRest(s), false);
  G.playTick(s, n += 40 * M); assert.ok(s.play.ms < 5 * S);
});
test('kaputte und alte Spielstände', () => {
  for (const x of [null, '', '{', '[]', '5', '{"v":1}', '{"v":1,"res":{"gold":"x"},"army":null,"log":[null],"stage":99,"pending":{"offer":"x"},"build":{"id":"q"},"heroes":[{"id":"zz"}],"own":[{}]}']) {
    const s = G.load(x, T); G.tick(s, T + H); G.deedsFor(s, 'krieger', T);
    assert.ok(Number.isFinite(s.res.gold), String(x)); assert.ok(s.stage <= STAGES.length);
  }
  assert.equal(G.parseSave('Quatsch', T), null);
});
test('Speichern und Laden verändert nichts', () => {
  const s = rich(G.newGame(T)); G.startUpgrade(s, 'mine', T); deed(s, 'held', 'altkontakt', T, 'Mia');
  G.addDeed(s, { name: 'Gitarre', kind: 'ruhe', size: 2 }); G.beginDeed(s, 'siegel', 'own1', T + 3 * H); G.playTick(s, T + 3 * H);
  assert.deepEqual(G.load(JSON.stringify(s), T + 9 * H), s);
});
test('neues Reich behält Chronik, Helden und eigene Taten', () => {
  const s = G.newGame(T); assert.equal(G.newDynasty(s, T).ok, false);
  deed(s, 'held', 'altkontakt'); G.addDeed(s, { name: 'Gitarre', kind: 'ruhe', size: 2 }); s.stage = STAGES.length;
  assert.ok(G.newDynasty(s, T).ok);
  assert.equal(s.stage, 0); assert.equal(s.dynasty, 2); assert.equal(s.heroes.length, 1); assert.equal(s.log.length, 1); assert.equal(s.own.length, 1);
});
test('Spiel ist bis zum Drachen schaffbar', () => {
  for (const heroes of [0, 4]) {
    const s = G.newGame(T); let now = T, day = 0, seals = 0;
    while (s.stage < STAGES.length && day < 60) {
      for (let v = 0; v < 6; v++) { // sechs Besuche am Tag
        now += 2 * H; G.tick(s, now);
        const boss = STAGES[s.stage].boss;
        if (!s.seals && (boss || s.lv.burg < 6) && v % 3 === 0 && deed(s, 'siegel', G.deedsFor(s, 'siegel', now)[0].id, now).ok) seals++;
        if (s.heroes.length < heroes && v === 5) deed(s, 'held', 'altkontakt', now);
        if (!boss) G.startUpgrade(s, 'burg', now);
        for (const id of Object.keys(s.lv).filter(i => i !== 'burg').sort((a, b) => s.lv[a] - s.lv[b])) G.startUpgrade(s, id, now);
        const t = STAGES[s.stage].type, best = { reiter: 'speer', speer: 'bogen', bogen: 'reiter' }[t] ?? 'reiter';
        const want = Math.min(G.marchLimit(s), s.army[best] + 40);
        for (const o in s.army) if (o !== best && G.beds(s) - G.armySize(s) < want - s.army[best] && s.army[o]) G.dismiss(s, o, s.army[o]);
        for (let n = 40; n; n = n >> 1) while (G.train(s, best, n).ok);
        const a = { [best]: Math.min(s.army[best], G.marchLimit(s)) };
        if (G.forecast(s, s.stage, a).ratio >= 1.05) G.fight(s, s.stage, a);
        if (s.stage >= STAGES.length) break;
      }
      now += 12 * H; day++;
    }
    console.log(`# ${heroes} Helden: Drache besiegt nach ${day} Tagen, ${seals} Siegel, Burg ${s.lv.burg}`);
    assert.equal(s.stage, STAGES.length); assert.ok(day >= 2 && day <= 21, `Tage: ${day}`);
  }
});
test('jedes Angebot hat Taten', () => { for (const o in OFFERS) if (o !== 'sanduhr') assert.ok(G.deedsFor(G.newGame(T), o, T).length); });
test('Aussehen: vier Stufen, nie rückwärts, Prachtbau auf der Höchststufe, Bilder vorhanden', () => {
  for (const id in BUILDINGS) {
    let last = 0; const seen = new Set();
    for (let l = 1; l <= BUILDINGS[id].max; l++) { const x = G.lookOf(id, l); assert.ok(x >= last && x <= last + 1); last = x; seen.add(x); assert.ok(existsSync(new URL(`../bilder/${id}-${x}.webp`, import.meta.url))); }
    assert.deepEqual([...seen], [1, 2, 3, 4]); assert.equal(G.lookOf(id, BUILDINGS[id].max - 1), 3); assert.equal(G.nextLook(id, BUILDINGS[id].max), undefined);
  }
});
