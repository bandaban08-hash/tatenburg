// Minispiel „Zahlenturm“: das Spiel, das die Werbung immer verspricht.
// Rückwärts aus einer Lösung gebaut, deshalb ist jeder Turm schaffbar.
function rng(seed) { let a = seed * 2654435761 >>> 0; return () => { a = a + 0x6d2b79f5 >>> 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }

// Ab Runde 2 muss es mindestens einen Raum geben, der zu früh betreten verliert.
export function makeTower(level) {
  for (let k = 0; ; k++) { const { game, trap } = build(level, level * 64 + k); if (trap || level === 1 || k > 60) return game; }
}
function build(level, seed) {
  const r = rng(seed), int = (a, b) => a + Math.floor(r() * (b - a + 1));
  const start = int(6, 14), towers = []; let v = start, foes = 0, trap = false;
  const count = level < 3 ? 2 : 3;
  for (let t = 0; t < count; t++) {
    const enter = v, rooms = [], floors = level === 1 ? 2 : Math.min(4, 2 + t + (level > 5 ? 1 : 0));
    const special = level > 1 && floors > 2 ? int(1, floors - 1) : -1;
    for (let f = 0; f < floors; f++) {
      if (f === special) {
        if (level > 3 && r() < 0.4) { const n = Math.max(1, Math.floor(v * 0.25)); rooms.push({ t: '-', n }); v -= n; } else { rooms.push({ t: 'x', n: 2 }); v *= 2; }
      } else {
        // später im Turm knapp unter der eigenen Stärke, damit die Reihenfolge zählt
        const n = Math.max(1, f ? Math.floor(v * (0.75 + r() * 0.2)) : Math.floor(v * (0.35 + r() * 0.5)));
        rooms.push({ t: 'foe', n, look: foes++ + level }); v += n;
      }
    }
    trap ||= rooms.some(x => x.t === 'foe' && x.n >= enter);
    for (let i = rooms.length - 1; i > 0; i--) { const j = int(0, i); [rooms[i], rooms[j]] = [rooms[j], rooms[i]]; }
    towers.push(rooms.map(x => ({ ...x, done: false })));
  }
  return { trap, game: { hero: start, at: 0, last: null, over: null, towers } };
}

export function enter(g, i) {
  const room = g.towers[g.at]?.[i];
  if (g.over || !room || room.done) return g;
  const n = { ...g, towers: g.towers.map(t => t.map(r => ({ ...r }))), last: i };
  if (room.t === 'foe' && room.n >= g.hero) return { ...n, over: 'lose' };
  n.hero = room.t === 'x' ? g.hero * room.n : room.t === '-' ? g.hero - room.n : g.hero + room.n;
  if (n.hero < 1) return { ...n, over: 'lose' };
  n.towers[g.at][i].done = true;
  if (n.towers[g.at].every(r => r.done)) { if (g.at === g.towers.length - 1) n.over = 'win'; else { n.at++; n.last = null; } }
  return n;
}
export const preview = r => (r.t === 'x' ? `×${r.n}` : r.t === '-' ? `−${r.n}` : String(r.n));
