// Spielregeln ohne Oberfläche. Jede Funktion bekommt den Zustand und die Zeit (ms).
// Aktionen liefern {ok:true,...} oder {ok:false, why}.
import { RES, BUILDINGS, BUILD_TIME, TROOPS, STAGES, HEROES, KINDS, DEEDS, BODY_LIMIT, OFFERS, PLAY_LIMIT, PLAY_RESET, SNOOZE, TOWER_WINS, LOOK_AT } from './data.js';

const no = why => ({ ok: false, why });
const sum = o => Object.values(o).reduce((a, b) => a + b, 0);
const scale = s => 1.6 ** (s.lv.burg - 1);
export const dayKey = t => { const d = new Date(t); return `${d.getFullYear()}-${d.getMonth() + 1}-${d.getDate()}`; };

export function newGame(now) {
  return {
    v: 1, t: now, savedAt: now, dynasty: 1, stage: 0, seals: 0, swap: 0,
    res: { gold: 300, holz: 300, korn: 300 },
    lv: Object.fromEntries(Object.keys(BUILDINGS).map(id => [id, 1])),
    army: { speer: 8, bogen: 4, reiter: 0 },
    build: null, pending: null, heroes: [], own: [], off: [], log: [],
    play: { ms: 0, last: now }, turm: { level: 1, day: '', wins: 0 },
  };
}

/* Spielstand lesen: alles Unbekannte oder Kaputte fällt auf den Startwert zurück. */
export function parseSave(json, now) {
  let r; try { r = JSON.parse(json); } catch { return null; }
  if (!r || typeof r !== 'object' || r.v !== 1) return null;
  const s = newGame(now), obj = x => (x && typeof x === 'object' ? x : {}), arr = x => (Array.isArray(x) ? x.filter(e => e && typeof e === 'object') : []);
  const num = (x, d, lo = 0, hi = 1e15) => (Number.isFinite(x) ? Math.min(hi, Math.max(lo, x)) : d);
  const int = (...a) => Math.floor(num(...a));
  s.t = num(r.t, now); s.savedAt = num(r.savedAt, 0);
  s.dynasty = int(r.dynasty, 1, 1, 99); s.stage = int(r.stage, 0, 0, STAGES.length); s.seals = int(r.seals, 0, 0, 99); s.swap = int(r.swap, 0);
  for (const k in s.res) s.res[k] = num(obj(r.res)[k], s.res[k]);
  for (const k in s.lv) s.lv[k] = int(obj(r.lv)[k], 1, 1, BUILDINGS[k].max);
  for (const k in s.army) s.army[k] = int(obj(r.army)[k], s.army[k], 0, 1e6);
  s.heroes = arr(r.heroes).filter((h, i, a) => HEROES.some(x => x.id === h.id) && a.findIndex(y => y.id === h.id) === i).map(h => ({ id: h.id, from: String(h.from ?? '') }));
  s.own = arr(r.own).filter(d => typeof d.name === 'string' && KINDS[d.kind] && [1, 2, 3].includes(d.size) && /^own\d+$/.test(d.id))
    .map(d => ({ id: d.id, name: d.name.slice(0, 80), kind: d.kind, size: d.size, max: 3 }));
  s.off = Array.isArray(r.off) ? r.off.filter(x => typeof x === 'string') : [];
  s.log = arr(r.log).filter(l => Number.isFinite(l.t) && KINDS[l.kind]).map(l => ({ t: l.t, id: String(l.id), name: String(l.name), kind: l.kind, note: String(l.note ?? '') }));
  const b = r.build, p = r.pending;
  if (b && BUILDINGS[b.id] && Number.isFinite(b.start) && Number.isFinite(b.end)) s.build = { id: b.id, start: b.start, end: b.end };
  if (p && OFFERS[p.offer] && Number.isFinite(p.start) && findDeed(s, p.deed)) s.pending = { offer: p.offer, deed: p.deed, start: p.start };
  const w = obj(r.turm); s.turm = { level: int(w.level, 1, 1, 1e6), day: String(w.day ?? ''), wins: int(w.wins, 0) };
  s.play = { ms: num(obj(r.play).ms, 0), last: num(obj(r.play).last, now) };
  return s;
}
export const load = (json, now) => parseSave(json, now) ?? newGame(now);

/* Zeit */
const bonus = (s, k) => s.heroes.reduce((a, h) => a + (HEROES.find(x => x.id === h.id)[k] ?? 0), 0);
export const capacity = s => Math.round(600 * 1.8 ** (s.lv.burg - 1));
export const rateAt = (s, lv) => Math.round(220 * 1.5 ** (lv - 1) * (1 + bonus(s, 'yield')) * (1 + 0.1 * (s.dynasty - 1)));
export const rates = s => ({ gold: rateAt(s, s.lv.mine), holz: rateAt(s, s.lv.wald), korn: rateAt(s, s.lv.hof) });

export function tick(s, now) {
  const dt = now - s.t;
  if (dt < 0) { // Uhr zurückgestellt: laufende Dinge mitverschieben, nichts verlieren
    if (s.build) { s.build.start += dt; s.build.end += dt; }
    if (s.pending) s.pending.start += dt;
    s.play.last += dt;
  } else {
    const cap = capacity(s), r = rates(s);
    for (const k in RES) if (s.res[k] < cap) s.res[k] = Math.min(cap, s.res[k] + r[k] * dt / 36e5);
  }
  s.t = now;
  if (s.build && now >= s.build.end) completeBuild(s);
}
function completeBuild(s) { s.lv[s.build.id] = Math.min(BUILDINGS[s.build.id].max, s.lv[s.build.id] + 1); s.build = null; }

/* Bauen und Ausbilden */
const canPay = (s, cost) => Object.keys(cost).every(k => s.res[k] >= cost[k]);
const pay = (s, cost) => { for (const k in cost) s.res[k] -= cost[k]; };
export function upgradeInfo(s, id) {
  const b = BUILDINGS[id], to = s.lv[id] + 1;
  if (to > b.max) return { max: true };
  const cost = Object.fromEntries(Object.entries(b.cost).map(([k, c]) => [k, Math.round(c * 1.8 ** (to - 2) / 10) * 10]));
  const why = s.build ? 'bau' : id !== 'burg' && to > s.lv.burg + 1 ? 'burg' : !canPay(s, cost) ? 'res' : b.seal && !s.seals ? 'siegel' : null;
  return { to, cost, time: BUILD_TIME[to], why };
}
export const lookOf = (id, lv) => (LOOK_AT[id] ?? LOOK_AT.other).filter(x => x <= lv).length;
export const nextLook = (id, lv) => (LOOK_AT[id] ?? LOOK_AT.other).find(x => x > lv);
export function startUpgrade(s, id, now) {
  tick(s, now);
  const u = upgradeInfo(s, id);
  if (u.max) return no('max'); if (u.why) return no(u.why);
  pay(s, u.cost); if (BUILDINGS[id].seal) s.seals--;
  s.build = { id, start: now, end: now + u.time };
  return { ok: true };
}
export const armySize = s => sum(s.army);
export const beds = s => 25 + 20 * s.lv.kaserne;
export const marchLimit = s => 20 + 15 * s.lv.halle;
export const trainMax = (s, type) => Math.max(0, Math.min(beds(s) - armySize(s), ...Object.entries(TROOPS[type].cost).map(([k, c]) => Math.floor(s.res[k] / c))));
export function train(s, type, n) {
  if (!Number.isInteger(n) || n < 1) return no('zahl');
  if (armySize(s) + n > beds(s)) return no('betten');
  if (n > trainMax(s, type)) return no('res');
  pay(s, Object.fromEntries(Object.entries(TROOPS[type].cost).map(([k, c]) => [k, c * n])));
  s.army[type] += n;
  return { ok: true };
}

// Entlassen gibt die Hälfte zurück, damit eine volle Kaserne nie zur Sackgasse wird
export function dismiss(s, type, n) {
  if (!Number.isInteger(n) || n < 1 || n > s.army[type]) return no('zahl');
  s.army[type] -= n;
  give(s, Object.fromEntries(Object.entries(TROOPS[type].cost).map(([k, c]) => [k, Math.floor(c * n / 2)])));
  return { ok: true };
}

/* Kampf: ohne Zufall, die Vorschau stimmt immer */
export const enemyPower = (s, i) => Math.round(STAGES[i].power * 1.25 ** (s.dynasty - 1));
export const match = (t, enemy) => (TROOPS[t].beats === enemy ? 1.5 : enemy && TROOPS[enemy].beats === t ? 0.7 : 1);
export function forecast(s, i, army) {
  const boost = (1 + 0.15 * (s.lv.kaserne - 1)) * (1 + bonus(s, 'attack'));
  const attack = Math.round(Object.entries(army).reduce((a, [t, n]) => a + n * TROOPS[t].power * match(t, STAGES[i].type), 0) * boost);
  const power = enemyPower(s, i), ratio = attack / power, win = ratio >= 1;
  const loss = (win ? 0.45 / ratio ** 1.5 : 0.35) * (1 - bonus(s, 'shield'));
  return { attack, power, ratio, win, losses: Object.fromEntries(Object.entries(army).map(([t, n]) => [t, Math.floor(n * loss)])) };
}
export function loot(s, i) { const n = Math.round(150 * 1.3 ** i / 10) * 10; return { gold: n, holz: n, korn: n }; }
export function fight(s, i, army) {
  if (i !== s.stage || !STAGES[i]) return no('ziel');
  if (!sum(army)) return no('leer');
  if (Object.entries(army).some(([t, n]) => !(n >= 0) || n > s.army[t]) || sum(army) > marchLimit(s)) return no('truppen');
  const boss = STAGES[i].boss;
  if (boss && !s.seals) return no('siegel');
  const f = forecast(s, i, army);
  for (const t in f.losses) s.army[t] -= f.losses[t];
  if (!f.win) return { ok: true, ...f };
  if (boss) s.seals--;
  const got = loot(s, i); give(s, got); s.stage++;
  return { ok: true, ...f, loot: got };
}
const give = (s, r) => { for (const k in r) s.res[k] += r[k]; };

/* Gute Taten */
export const allDeeds = s => [...DEEDS, ...s.own];
export const findDeed = (s, id) => allDeeds(s).find(d => d.id === id);
export const nextHero = s => HEROES.find(h => !s.heroes.some(x => x.id === h.id));
export const doneToday = (s, now) => s.log.filter(l => dayKey(l.t) === dayKey(now));
export function deedsFor(s, offer, now) {
  const o = OFFERS[offer], today = doneToday(s, now), body = today.filter(l => l.kind === 'bewegung').length;
  const on = allDeeds(s).filter(d => !s.off.includes(d.id) && d.size >= o.size);
  const right = o.kind && on.some(d => d.kind === o.kind) ? on.filter(d => d.kind === o.kind) : on;
  return right.filter(d => today.filter(l => l.id === d.id).length < d.max && (d.kind !== 'bewegung' || body < BODY_LIMIT))
    .sort((a, b) => a.size - b.size);
}
export function suggestion(s, offer, now) { // kleinste passende Tat, wechselt nach jeder Tat und auf Wunsch
  const all = deedsFor(s, offer, now), small = all.filter(d => d.size === all[0].size);
  return small[(s.swap + s.log.length * 4 + Object.keys(OFFERS).indexOf(offer) * 5) % small.length];
}
export function offerReward(s, offer) {
  const n = x => Math.round(x * scale(s) / 10) * 10;
  if (offer === 'krieger') return { res: { gold: n(100) }, army: { speer: 4 + s.lv.burg * 2, bogen: 4 + s.lv.burg * 2, reiter: 2 + s.lv.burg * 2 } };
  if (offer === 'vorrat') return { res: { gold: n(300), holz: n(300), korn: n(300) } };
  if (offer === 'siegel') return { seals: 1 };
  if (offer === 'held') return { hero: nextHero(s) };
  return { build: s.build?.id };
}
export function offerOpen(s, offer) {
  if (offer === 'sanduhr') return !!s.build;
  if (offer === 'held') return !!nextHero(s);
  return true;
}
export function beginDeed(s, offer, id, now) {
  tick(s, now);
  if (!offerOpen(s, offer)) return no('angebot');
  if (!deedsFor(s, offer, now).some(d => d.id === id)) return no('tat');
  s.pending = { offer, deed: id, start: now };
  return { ok: true };
}
export const timeLeft = (s, now) => Math.max(0, s.pending.start + (findDeed(s, s.pending.deed).sec ?? 0) * 1e3 - now);
export function finishDeed(s, now, note = '') {
  tick(s, now);
  if (!s.pending) return no('keine');
  if (timeLeft(s, now)) return no('timer');
  const { offer, deed } = s.pending, d = findDeed(s, deed);
  let reward = offerReward(s, offer);
  if (!offerOpen(s, offer)) reward = { ...offerReward(s, 'vorrat'), fallback: true }; // eine Tat ist nie umsonst
  give(s, reward.res ?? {});
  for (const t in reward.army) s.army[t] += reward.army[t];
  s.seals += reward.seals ?? 0;
  note = note.trim().slice(0, 60);
  if (reward.hero) s.heroes.push({ id: reward.hero.id, from: note });
  if (reward.build) completeBuild(s);
  s.log.push({ t: now, id: d.id, name: d.name, kind: d.kind, note });
  s.pending = null;
  return { ok: true, offer, reward };
}
export function addDeed(s, { name, kind, size }) {
  name = String(name).trim().slice(0, 80);
  if (!name || !KINDS[kind] || ![1, 2, 3].includes(size)) return no('eingabe');
  const id = 'own' + (1 + Math.max(0, ...s.own.map(d => +d.id.slice(3)), ...s.log.map(l => +(/^own(\d+)$/.exec(l.id)?.[1] ?? 0))));
  s.own.push({ id, name, kind, size, max: 3 });
  return { ok: true };
}
export function removeDeed(s, id) { s.own = s.own.filter(d => d.id !== id); if (s.pending?.deed === id) s.pending = null; }

/* Minispiel: drei Siege am Tag bringen Beute, der Rest ist nur Spaß */
export const towerLoot = (s, now) => (s.turm.day === dayKey(now) ? Math.max(0, TOWER_WINS - s.turm.wins) : TOWER_WINS);
export function winTower(s, now) {
  tick(s, now);
  const left = towerLoot(s, now), n = Math.round(60 * scale(s) / 10) * 10, got = left ? { gold: n, holz: n, korn: n } : null;
  if (s.turm.day !== dayKey(now)) s.turm = { ...s.turm, day: dayKey(now), wins: 0 };
  s.turm.wins++; s.turm.level++;
  if (got) give(s, got);
  return { ok: true, loot: got };
}

/* Pause statt Sog */
export function playTick(s, now) {
  const dt = now - s.play.last;
  if (dt >= PLAY_RESET) s.play.ms = 0;
  else if (dt > 0 && !s.pending) s.play.ms += Math.min(dt, 2e3);
  s.play.last = now;
}
export const needsRest = s => s.play.ms >= PLAY_LIMIT && !s.pending;
export const snooze = s => { s.play.ms = PLAY_LIMIT - SNOOZE; };

export function newDynasty(s, now) {
  if (s.stage < STAGES.length) return no('drache');
  const { heroes, own, off, log, dynasty, play, swap, turm } = s;
  Object.assign(s, newGame(now), { heroes, own, off, log, play, swap, turm, dynasty: dynasty + 1 });
  return { ok: true };
}
