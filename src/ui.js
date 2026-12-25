import * as G from './game.js';
import { RES, BUILDINGS, TROOPS, STAGES, HEROES, KINDS, SIZES, DEEDS, BODY_LIMIT, OFFERS } from './data.js';
import { makeTower, enter, preview } from './turm.js';
import * as Tiefe from './tiefe.js';
import { icon, navIcon, scene, buildingArt, monster, hero, big } from './art.js';

const KEY = 'tatenburg', $ = id => document.getElementById(id), dlg = $('dlg');
const esc = x => String(x).replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
const num = n => Math.floor(n).toLocaleString('de-DE');
const dur = ms => { const s = Math.ceil(ms / 1e3), m = Math.floor(s / 60), h = Math.floor(m / 60); return h ? `${h} Std ${m % 60} Min` : m ? `${m} Min ${s % 60} s` : `${s} s`; };
const clock = ms => { const s = Math.ceil(ms / 1e3); return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`; };
const plural = (n, one, many) => `${num(n)} ${n === 1 ? one : many}`;
const label = Object.fromEntries(Object.entries(BUILDINGS).map(([k, b]) => [k, b.name]));

let s, view = 'burg', modal = null, stored = true, toastT, last = 0, topHtml = '', aufgeklappt = false, geneigt = false;
const merke = () => { try { localStorage.setItem(KEY + '-neigen', '1'); } catch { /* dann eben jedes Mal */ } };
try { geneigt = localStorage.getItem(KEY + '-neigen') === '1'; } catch { /* kein Speicher */ }

/* Speichern: nur in diesem Browser */
function save() { s.savedAt = Date.now(); try { localStorage.setItem(KEY, JSON.stringify(s)); stored = true; } catch { stored = false; } }
const read = () => { try { return localStorage.getItem(KEY); } catch { stored = false; return null; } };
const toast = t => { const e = $('toast'); e.textContent = t; try { e.hidePopover(); e.showPopover(); } catch { /* alter Browser */ } clearTimeout(toastT); toastT = setTimeout(() => { try { e.hidePopover(); } catch { /* egal */ } }, 2800); };

const cost = (c, have = true) => `<span class="wrap">${Object.entries(c).map(([k, n]) => `<span class="${have && s.res[k] < n ? 'short' : ''}">${icon(k)} <span class="sr" aria-label="${RES[k]}">${num(n)}</span></span>`).join('')}</span>`;
const units = a => Object.entries(a).filter(([, n]) => n).map(([t, n]) => `<span>${icon(t)} ${num(n)} ${TROOPS[t].name}</span>`).join('');

/* Ansichten */
function buildBar() {
  if (!s.build) return '';
  const { id, start, end } = s.build, t = Date.now();
  return `<div class="row"><b>${label[id]} wird Stufe ${s.lv[id] + 1}</b><span id="left">${dur(Math.max(0, end - t))}</span></div>
    <div class="bar"><i id="prog" style="width:${Math.min(100, 100 * (t - start) / (end - start))}%"></i></div>
    <button data-a="offer" data-v="sanduhr">Mit einer kleinen Tat sofort fertig</button>`;
}
const views = {
  burg() {
    const st = STAGES[s.stage];
    return `<div>${scene(s.lv, s.build?.id, Tiefe.fragt() && !geneigt ? '<button class="neig" data-a="neigen">3D durch Neigen</button>' : '')}<section class="panel now">
      ${s.pending ? `<div class="row"><b>Deine Tat läuft: ${esc(G.findDeed(s, s.pending.deed).name)}</b><button class="go" data-a="pending">Weiter</button></div>` : ''}
      ${buildBar() || '<p><b>Dein Baumeister hat frei.</b> Tippe auf ein Gebäude, um es auszubauen.</p>'}
      <div class="row"><span>${st ? `Nächster Gegner: <b>${st.name}</b>` : '<b>Alle Gegner sind besiegt.</b>'}</span><button data-a="go" data-v="karte">Zur Karte</button></div>
      <small>${plural(G.armySize(s), 'Krieger', 'Krieger')} in der Kaserne, ${G.beds(s)} Schlafplätze${stored ? '' : '. Dieser Browser speichert nicht: Sichere deinen Spielstand unter „Taten“.'}</small></section></div>`;
  },
  karte() {
    const done = s.stage >= STAGES.length;
    return `<div class="trail"><h1>Das Land Irgendwann</h1><p>Besiege, was dich aufhält.${s.dynasty > 1 ? ` Dies ist dein ${s.dynasty}. Reich.` : ''}</p>
      ${done ? `<div class="panel" style="border-radius:20px;margin-top:16px;display:grid;gap:12px"><h2>Irgendwann ist heute</h2><p>Der Drache ist besiegt, mit ${plural(s.log.length, 'guten Tat', 'guten Taten')}. Du kannst hier aufhören. Oder du gründest ein neues Reich mit stärkeren Gegnern und behältst Helden und Chronik.</p><button class="go" data-a="dynasty">Neues Reich gründen</button></div>` : ''}
      <ol>${STAGES.map((st, i) => {
        const c = i < s.stage ? 'done' : i === s.stage ? 'next' : 'later';
        return `<li class="${c} ${st.boss ? 'boss' : ''}">${monster(i)}<div>${c === 'later' ? `<b>${st.boss ? 'Etwas Großes' : 'Unbekannt'}</b>` : `<h3>${st.name}</h3>`}${c === 'done' ? '<small>Besiegt</small>' : ''}
        ${c === 'next' ? `<p>${st.text}</p><p style="margin:6px 0 10px"><b>Stärke ${num(G.enemyPower(s, i))}</b>${st.type ? `, kämpft wie ${TROOPS[st.type].name}` : ', kämpft mit allem'}${st.boss ? `<br>${icon('siegel')} Kostet bei Sieg ein Königssiegel` : ''}</p><button class="go" data-a="army">Angreifen</button>` : ''}</div></li>`;
      }).join('')}</ol></div>`;
  },
  shop() {
    const now = Date.now();
    return `<div class="shop"><h1>Der total faire Shop</h1><p>Heute alles für 0,00 €. Wir nehmen nur gute Taten.</p>${adCard(now)}<div class="offers">${Object.entries(OFFERS).filter(([k]) => k !== 'sanduhr' || s.build).map(([k, o]) => {
      const h = G.nextHero(s), open = G.offerOpen(s, k), d = open && G.suggestion(s, k, now), r = open && G.offerReward(s, k);
      const pic = k === 'held' ? (h ? hero(h.id) : big('taten')) : big({ sanduhr: 'sanduhr', siegel: 'siegel', krieger: 'speer', vorrat: 'gold' }[k]);
      const text = k === 'held' ? (h ? `<b>${h.name}</b><br>${h.text}<br><small>${o.text}</small>` : 'Alle Helden wohnen schon bei dir.') : r.army ? `<span class="wrap">${units(r.army)}</span>${cost(r.res, false)}` : r.res ? cost(r.res, false) : `${o.text}${k === 'siegel' ? `<br><small>Du hast ${s.seals}</small>` : ''}`;
      return `<article class="offer ${k === 'held' ? 'big' : ''}"><span class="tag">${o.tag}</span>${pic}<h2>${o.name}</h2><div>${text}</div>${open ? `<div class="buy">${d ? `<button class="go" data-a="deed" data-v="${k}" data-d="${d.id}">Preis: ${esc(d.name)}</button><button class="link" data-a="offer" data-v="${k}">Lieber eine andere Tat</button>` : '<p>Für heute sind alle passenden Taten getan oder abgeschaltet. Morgen wieder.</p>'}</div>` : ''}</article>`;
    }).join('')}</div><p style="margin:18px 0 0"><small style="color:var(--ink)">* 80 % von nichts. Dieses Angebot läuft nie ab.</small></p></div>`;
  },
  taten() {
    const today = G.doneToday(s, Date.now()), body = today.filter(l => l.kind === 'bewegung').length;
    return `<div class="deeds"><h1>${s.log.length ? plural(s.log.length, 'gute Tat', 'gute Taten') : 'Deine guten Taten'}</h1>
      <p>${today.length ? `Heute ${today.length}.` : 'Heute noch keine. Kein Problem, hier läuft nichts ab.'}${body >= BODY_LIMIT ? ' Dein Körper hat für heute genug getan.' : ''}</p>
      <div class="tally">${Object.entries(KINDS).map(([k, n]) => `<div>${icon(k)}<b>${s.log.filter(l => l.kind === k).length}</b>${n}</div>`).join('')}</div>
      ${s.log.length ? `<section><h2>Chronik</h2><ul class="list">${s.log.slice(-15).reverse().map(l => `<li>${icon(l.kind)}<span>${esc(l.name)}${l.note ? `<br><small>${esc(l.note)}</small>` : ''}</span><small>${new Date(l.t).toLocaleDateString('de-DE', { day: 'numeric', month: 'short' })}</small></li>`).join('')}</ul></section>` : ''}
      <section><h2>Helden</h2><div class="heroes">${HEROES.map(h => { const o = s.heroes.find(x => x.id === h.id); return `<div class="${o ? '' : 'no'}">${hero(h.id)}<b>${h.name}</b><br><small>${h.text}${o?.from ? `<br>dank ${esc(o.from)}` : ''}</small></div>`; }).join('')}</div></section>
      <section><h2>Welche Taten passen zu dir?</h2><p>Abgehakte Taten schlägt dir das Spiel vor.</p>${Object.entries(KINDS).map(([k, n]) => `<h3 style="margin-top:18px">${icon(k)} ${n}</h3><ul class="list">${G.allDeeds(s).filter(d => d.kind === k).map(d => `<li><label class="pick"><input type="checkbox" id="on-${d.id}" data-a="toggle" data-v="${d.id}" ${s.off.includes(d.id) ? '' : 'checked'}><span>${esc(d.name)}</span></label><small>${SIZES[d.size]}</small>${/^own/.test(d.id) ? `<button data-a="remove" data-v="${d.id}" aria-label="${esc(d.name)} löschen">Löschen</button>` : ''}</li>`).join('')}</ul>`).join('')}</section>
      <section><h2>Eigene Tat</h2><form id="own"><input type="text" id="own-name" maxlength="80" required placeholder="Zum Beispiel: 10 Minuten Gitarre üben" aria-label="Deine Tat"><div class="two"><select id="own-kind" aria-label="Art">${Object.entries(KINDS).map(([k, n]) => `<option value="${k}">${n}</option>`).join('')}</select><select id="own-size" aria-label="Größe">${Object.entries(SIZES).map(([k, n]) => `<option value="${k}">${n}</option>`).join('')}</select></div><button class="go">Hinzufügen</button></form></section>
      <section><h2>Spielstand sichern</h2><p>Alles liegt nur in diesem Browser. Mit dem Code ziehst du auf ein anderes Gerät um. Er enthält auch deine Notizen.</p><form id="load"><button type="button" data-a="copy">Code kopieren</button><textarea id="code" rows="3" aria-label="Spielstand-Code" placeholder="Code hier einfügen"></textarea><button>Code laden</button></form></section></div>`;
  },
};

/* Minispiel aus der Werbung */
function adCard(now) {
  const n = G.towerLoot(s, now);
  return `<article class="ad"><small>Anzeige</small><div class="scene2">${hero('selma')}<b class="n">12</b>${monster(1)}<b class="n foe">11</b>${monster(3)}<b class="n foe">22</b></div><h2>Nur 1 % schaffen Runde ${s.turm.level}!</h2>
    <p>Das Spiel aus der Werbung. Nur dass es hier wirklich drin ist und niemand absichtlich verliert.</p><button class="go" data-a="turm">Jetzt spielen, ohne Download</button><small>${n ? `Noch ${plural(n, 'Sieg', 'Siege')} mit Beute heute` : 'Heute nur noch zum Spaß, Beute gibt es morgen wieder'}</small></article>`;
}
const towerRoom = (g, t, i, r) => {
  const here = t === g.at, me = here && g.last === i;
  const what = r.t === 'foe' ? `Gegner mit Stärke ${r.n}` : r.t === 'x' ? `Zaubertrank mal ${r.n}` : `Falle minus ${r.n}`;
  return `<button class="room ${r.done ? 'done' : ''} ${me && g.over === 'lose' ? 'lost' : ''}" data-a="room" data-v="${i}" ${!here || r.done || g.over ? 'disabled' : ''} aria-label="${r.done ? 'Leer' : what}">${me ? `<span class="me">${hero('selma')}<b class="n">${num(g.hero)}</b></span>` : ''}${r.done ? '' : `<span>${r.t === 'foe' ? monster(r.look % 11) : `<i class="potion ${r.t === '-' ? 'bad' : ''}"></i>`}<b class="n ${r.t === 'x' ? 'plus' : 'foe'}">${r.t === 'foe' ? num(r.n) : preview(r)}</b></span>`}</button>`;
};

/* Dialoge */
const reasons = { res: 'Dir fehlen Vorräte', bau: 'Der Baumeister ist beschäftigt', burg: 'Erst den Burgfried ausbauen' };
const modals = {
  bau({ id }) {
    const b = BUILDINGS[id], u = G.upgradeInfo(s, id), l = s.lv[id];
    const gain = b.makes ? `${RES[b.makes]} pro Stunde: ${num(G.rateAt(s, l))}${u.max ? '' : ` → ${num(G.rateAt(s, l + 1))}`}`
      : id === 'burg' ? `Platz je Vorrat: ${num(G.capacity(s))}${u.max ? '' : ` → ${num(600 * 1.8 ** l)}`}`
        : id === 'halle' ? `Truppen pro Angriff: ${G.marchLimit(s)}${u.max ? '' : ` → ${G.marchLimit(s) + 15}`}`
          : `Schlafplätze: ${G.beds(s)}${u.max ? '' : ` → ${G.beds(s) + 20}`}, Angriff +${(l - 1) * 15} %${u.max ? '' : ` → +${l * 15} %`}`;
    const nl = G.nextLook(id, l);
    return `<div class="in"><div class="stage">${buildingArt(id, l)}${nl === l + 1 ? `<span class="soon">${buildingArt(id, nl)}</span>` : ''}</div><div><h2>${b.name}, Stufe ${l}</h2><p>${b.text}</p>${nl ? `<small>Ab Stufe ${nl} sieht dieses Gebäude ganz anders aus.</small>` : '<small>Schöner wird es nicht: Das ist die Prachtausführung.</small>'}</div><p><b>${gain}</b></p>
      ${s.build?.id === id ? buildBar() : u.max ? '<p>Höchste Stufe erreicht.</p>' : `<div class="wrap">${cost(u.cost)}${b.seal ? `<span class="${s.seals ? '' : 'short'}">${icon('siegel')} 1 Königssiegel</span>` : ''}<span>Bauzeit ${dur(u.time)}</span></div>
      ${u.why === 'siegel' ? '<button class="go" data-a="offer" data-v="siegel">Siegel mit einer guten Tat verdienen</button>' : `<button class="go" data-a="up" data-v="${id}" ${u.why ? 'disabled' : ''}>${reasons[u.why] ?? `Auf Stufe ${u.to} ausbauen`}</button>`}
      ${u.why === 'res' ? '<button data-a="offer" data-v="vorrat">Vorräte mit einer kleinen Tat holen</button>' : ''}`}
      ${id === 'kaserne' ? `<h3>Truppen (${G.armySize(s)} von ${G.beds(s)})</h3>${Object.entries(TROOPS).map(([t, x]) => { const m = G.trainMax(s, t); return `<div class="unit">${icon(t)}<span><b>${num(s.army[t])} ${x.name}</b><br><small>stark gegen ${TROOPS[x.beats].name}</small></span>${cost(x.cost)}<div class="wrap">${[1, 5, 20].map(n => `<button data-a="train" data-v="${t}" data-n="${n}" ${n > m ? 'disabled' : ''}>+${n}</button>`).join('')}<button class="link" data-a="dismiss" data-v="${t}" ${s.army[t] ? '' : 'disabled'}>${Math.min(5, s.army[t]) || 5} entlassen</button></div></div>`; }).join('')}<small>Wer entlassen wird, bringt die Hälfte seiner Kosten zurück.</small>` : ''}</div>`;
  },
  army(m) {
    const st = STAGES[s.stage], strong = Object.keys(TROOPS).find(t => TROOPS[t].beats === st.type);
    return `<div class="in"><div class="stage">${monster(s.stage)}</div><div><h2>${st.name}</h2><p>${strong ? `Am besten helfen <b>${TROOPS[strong].name}</b>.` : 'Gegen den Drachen hat keine Truppe einen Vorteil.'} Es dürfen ${G.marchLimit(s)} ausrücken.</p></div>
      ${Object.keys(TROOPS).map(t => `<div class="unit">${icon(t)}<label for="n-${t}"><b>${TROOPS[t].name}</b></label><b id="c-${t}">${m.army[t]} von ${s.army[t]}</b><input type="range" id="n-${t}" data-t="${t}" min="0" max="${s.army[t]}" value="${m.army[t]}" ${s.army[t] ? '' : 'disabled'}></div>`).join('')}
      <div id="fc">${forecastHtml(m)}</div></div>`;
  },
  result({ r, i }) {
    const lost = units(r.losses);
    return `<div class="in mid"><div class="clash ${r.win ? 'win' : 'lose'}">${icon('speer')}${monster(i)}</div><h2>${r.win ? 'Sieg!' : 'Diesmal nicht'}</h2><p>${r.win ? `${STAGES[i].name}: besiegt.` : 'Mehr oder passendere Truppen helfen. Dein Siegel behältst du.'}</p>
      ${r.loot ? `<div><b>Beute</b><br>${cost(r.loot, false)}</div>` : ''}<div><b>Verluste</b><br>${lost ? `<span class="wrap">${lost}</span>` : 'keine'}</div><button class="go" data-a="close">Weiter</button></div>`;
  },
  offer({ offer }) {
    const o = OFFERS[offer], list = G.deedsFor(s, offer, Date.now());
    return `<div class="in"><div><h2>${o.name}</h2><p>Such dir aus, womit du bezahlst.</p></div>${list.length ? `<ul class="list">${list.map(d => `<li>${icon(d.kind)}<span>${esc(d.name)}</span><button class="go" data-a="deed" data-v="${offer}" data-d="${d.id}">Los</button></li>`).join('')}</ul>` : '<p>Für heute sind alle passenden Taten getan oder abgeschaltet. Morgen geht es weiter, und deine Burg arbeitet solange für dich.</p>'}</div>`;
  },
  pending(m) {
    const p = s.pending, d = G.findDeed(s, p.deed), left = G.timeLeft(s, Date.now());
    const who = d.kind === 'kontakt';
    return `<div class="in mid">${big(d.kind)}<h2>${esc(d.name)}</h2>${d.sec ? `<div class="clock" id="clock">${clock(left)}</div>` : '<p>Lass dir Zeit. Das Spiel wartet, auch wenn du es schließt.</p>'}
      ${d.kind === 'bewegung' ? '<small>In deinem Tempo. Wenn etwas wehtut, hör auf und nimm eine andere Tat.</small>' : ''}
      ${who ? `<input type="text" id="note" maxlength="60" placeholder="Wer war es? (nur wenn du magst)" aria-label="Wer war es?" value="${esc(m.note ?? '')}">` : ''}
      <button class="go" id="done" data-a="done" ${left ? 'disabled' : ''}>Geschafft, ehrlich!</button><button class="link" data-a="cancel">Doch nicht</button></div>`;
  },
  reward({ r }) {
    const w = r.reward, h = w.hero;
    return `<div class="in mid">${h ? hero(h.id) : w.build ? buildingArt(w.build, s.lv[w.build]) : big(w.seals ? 'siegel' : w.army ? 'speer' : 'gold')}<h2>${h ? `${h.name} zieht ein!` : w.build ? `${label[w.build]} ${newLook(w.build) ? 'erstrahlt in neuem Glanz' : 'ist fertig'}!` : 'Gut gemacht!'}</h2>
      ${w.fallback ? '<p>Das Angebot hatte sich schon erledigt. Umsonst war deine Tat nicht:</p>' : ''}${h ? `<p>${h.text}</p>` : ''}${w.seals ? '<p>Ein Königssiegel gehört dir.</p>' : ''}${w.army ? `<span class="wrap" style="justify-content:center">${units(w.army)}</span>` : ''}${w.res ? cost(w.res, false) : ''}<button class="go" data-a="close">Weiter</button></div>`;
  },
  rest: () => `<div class="in mid night">${big('ruhe')}<h2>Dein Volk schläft, geh auch.</h2><p>Du spielst seit etwa 20 Minuten. Deine Felder, Minen und Baustellen arbeiten ohne dich weiter.</p><small>Du verpasst nichts. Versprochen.</small><button class="link" data-a="snooze">Noch 5 Minuten</button></div>`,
  turm({ g, loot }) {
    return `<div class="in turm"><div><h2>Runde ${s.turm.level - (g.over === 'win' ? 1 : 0)}</h2><p>${g.over === 'win' ? 'Geschafft! Du gehörst jetzt zu dem 1 %, sagt die Werbung.' : g.over === 'lose' ? 'Der war zu stark. Du darfst nur Räume mit kleinerer Zahl stürmen.' : 'Besiege Kleinere und wachse um ihre Zahl. Räume erst einen Turm ganz leer.'}</p></div>
      <div class="field"><div class="start">${g.last === null && !g.over ? `<span class="me">${hero('selma')}<b class="n">${num(g.hero)}</b></span>` : ''}</div>${g.towers.map((t, k) => `<div class="tower ${k === g.at ? 'now2' : ''}">${t.map((r, i) => towerRoom(g, k, i, r)).join('')}</div>`).join('')}</div>
      <p class="mine2">Deine Stärke: <b>${num(g.hero)}</b></p>
      ${g.over === 'win' ? `${loot ? `<div><b>Beute</b> ${cost(loot, false)}</div>` : '<p>Für heute gab es schon genug Beute, das hier war nur zum Spaß.</p>'}<button class="go" data-a="turm">Nächste Runde</button><button data-a="close">Genug gespielt</button>` : `<button ${g.over ? 'class="go"' : ''} data-a="turm">Runde neu starten</button>`}</div>`;
  },
  sure: ({ text, yes }) => `<div class="in mid"><h2>${text}</h2><button class="go" data-a="${yes}">Ja</button><button data-a="close">Nein</button></div>`,
};
function forecastHtml(m) {
  const f = G.forecast(s, s.stage, m.army), n = Object.values(m.army).reduce((a, b) => a + b), boss = STAGES[s.stage].boss;
  const lost = Object.values(f.losses).reduce((a, b) => a + b);
  return `<div class="in" style="padding:0"><div class="row"><b>Deine Stärke ${num(f.attack)}</b><b>Gegner ${num(f.power)}</b></div><div class="bar ${f.win ? '' : 'bad'}"><i style="width:${Math.min(100, f.ratio * 100)}%"></i></div>
    <p class="${f.win ? 'good' : 'poor'}">${!n ? 'Wähle Truppen aus.' : f.win ? `Du gewinnst und verlierst dabei ${lost}.` : `Das reicht nicht. Du würdest ${lost} verlieren.`}</p>
    ${boss && !s.seals ? '<button class="go" data-a="offer" data-v="siegel">Siegel mit einer guten Tat verdienen</button>' : `<button class="go" data-a="fight" ${f.win ? '' : 'disabled'}>Angriff!</button>`}
    ${f.win ? '' : '<div class="wrap"><button data-a="bau" data-v="kaserne">Truppen ausbilden</button><button data-a="offer" data-v="krieger">Krieger-Paket holen</button></div>'}</div>`;
}

/* Zeichnen */
function drawTop() {
  const cap = G.capacity(s);
  const html = Object.keys(RES).map(k => `<span class="${s.res[k] >= cap ? 'full' : ''}">${icon(k)} <span aria-label="${RES[k]}${s.res[k] >= cap ? ', Lager voll' : ''}">${num(s.res[k])}</span></span>`).join('') + `<span>${icon('siegel')} <span aria-label="Königssiegel">${s.seals}</span></span>`;
  if (html !== topHtml) $('res').innerHTML = topHtml = html; // sonst flackern die Symbole
}
function draw(top) {
  drawTop();
  $('nav').innerHTML = Object.entries({ burg: 'Burg', karte: 'Karte', shop: 'Shop', taten: 'Taten' }).map(([k, n]) => `<button data-a="go" data-v="${k}" ${k === view ? 'aria-current="page"' : ''}>${navIcon(k)}${n}</button>`).join('');
  const keep = top ? 0 : $('view').scrollTop, typed = [...$('view').querySelectorAll('input[type=text],textarea,select')].map(e => [e.id, e.value]);
  $('view').className = view; $('view').innerHTML = views[view]();
  if (view === 'burg' && (top || !aufgeklappt)) { if (!aufgeklappt) $('view').querySelector('.scene').classList.add('auf'); aufgeklappt = true; Tiefe.schwingen(); }
  for (const [id, v] of typed) if ($(id) && v) $(id).value = v;
  $('view').scrollTop = keep;
  if (modal) drawModal();
}
function drawModal() {
  const keep = dlg.scrollTop;
  dlg.innerHTML = modals[modal.k](modal) + (['rest', 'pending'].includes(modal.k) ? '' : '<button class="close" data-a="close" aria-label="Schließen">×</button>');
  if (!dlg.open) dlg.showModal();
  dlg.scrollTop = keep;
}
const open = (k, x = {}) => { modal = { k, ...x }; dlg.scrollTop = 0; draw(); };
const close = () => { modal = null; if (dlg.open) dlg.close(); };
const go = v => { view = v; draw(true); if (v === 'karte' && s.stage) document.querySelector('.next')?.scrollIntoView({ block: 'center' }); };

function autoArmy() { // Vorschlag: beste Truppen zuerst, bis das Marschlimit voll ist
  let room = G.marchLimit(s); const e = STAGES[s.stage].type, a = { speer: 0, bogen: 0, reiter: 0 };
  for (const t of Object.keys(TROOPS).sort((x, y) => G.match(y, e) * TROOPS[y].power - G.match(x, e) * TROOPS[x].power)) { a[t] = Math.min(room, s.army[t]); room -= a[t]; }
  return a;
}
const acts = {
  go: d => { close(); go(d.v); },
  close: () => { close(); draw(); },
  bau: d => open('bau', { id: d.v }),
  up: d => { if (G.startUpgrade(s, d.v, Date.now()).ok) { close(); toast('Die Bauleute legen los.'); } draw(); },
  train: d => { G.train(s, d.v, +d.n); draw(); },
  dismiss: d => { G.dismiss(s, d.v, Math.min(5, s.army[d.v])); draw(); },
  army: () => open('army', { army: autoArmy() }),
  fight: () => { const i = s.stage, r = G.fight(s, i, modal.army); if (r.ok) open('result', { r, i }); else draw(); },
  offer: d => open('offer', { offer: d.v }),
  deed: d => { if (s.pending) { toast('Eine Tat nach der anderen.'); return open('pending'); } if (G.beginDeed(s, d.v, d.d, Date.now()).ok) open('pending'); else { close(); draw(); toast('Dieses Angebot passt gerade nicht mehr.'); } },
  pending: () => open('pending'),
  turm: () => open('turm', { g: makeTower(s.turm.level) }),
  room: d => {
    if (modal?.k !== 'turm') return;
    const g = enter(modal.g, +d.v); if (g === modal.g) return;
    modal.g = g; if (g.over === 'win') modal.loot = G.winTower(s, Date.now()).loot;
    draw();
  },
  done: () => { const r = G.finishDeed(s, Date.now(), $('note')?.value ?? ''); if (r.ok) open('reward', { r }); },
  cancel: () => { s.pending = null; close(); draw(); },
  snooze: () => { G.snooze(s); close(); draw(); },
  toggle: d => { s.off = s.off.includes(d.v) ? s.off.filter(x => x !== d.v) : [...s.off, d.v]; draw(); $('on-' + d.v)?.focus(); },
  remove: d => { G.removeDeed(s, d.v); draw(); },
  dynasty: () => open('sure', { text: 'Neues Reich gründen? Burg und Truppen beginnen von vorn.', yes: 'dynastyYes' }),
  dynastyYes: () => { G.newDynasty(s, Date.now()); close(); go('burg'); },
  async copy() {
    const c = btoa(String.fromCharCode(...new TextEncoder().encode(JSON.stringify(s))).toString());
    try { await navigator.clipboard.writeText(c); toast('Code kopiert.'); } catch { $('code').value = c; $('code').select(); toast('Code steht im Feld. Bitte von Hand kopieren.'); }
  },
  neigen: async () => { geneigt = await Tiefe.neigen(); if (geneigt) { document.querySelector('.neig')?.remove(); merke(); } else toast('Ohne Erlaubnis geht es auch: Zieh mit dem Finger über die Burg.'); },
  loadYes: () => { s = modal.save; close(); go('burg'); toast('Spielstand geladen.'); },
};
function run(el) { G.tick(s, Date.now()); const f = acts[el.dataset.a]; if (f) { f(el.dataset); save(); } }

function start(hot) {
  const now = Date.now(), a = G.parseSave(read(), now), b = hot?.s && G.parseSave(hot.s, now);
  s = a && b ? (b.savedAt > a.savedAt ? b : a) : a ?? b ?? G.newGame(now);
  if (hot?.view in views) view = hot.view;
  G.tick(s, now);
  document.addEventListener('click', e => { const el = e.target.closest('[data-a]'); if (el && !el.disabled) run(el); });
  document.addEventListener('keydown', e => { if ((e.key === 'Enter' || e.key === ' ') && e.target.matches?.('g[data-a]')) { e.preventDefault(); run(e.target); } });
  document.addEventListener('input', e => {
    if (e.target.id === 'note') modal.note = e.target.value;
    const t = e.target.dataset.t; if (!t || modal?.k !== 'army') return;
    const others = Object.entries(modal.army).reduce((x, [k, n]) => x + (k === t ? 0 : n), 0);
    modal.army[t] = Math.min(+e.target.value, G.marchLimit(s) - others); e.target.value = modal.army[t];
    $('c-' + t).textContent = `${modal.army[t]} von ${s.army[t]}`; $('fc').innerHTML = forecastHtml(modal);
  });
  document.addEventListener('submit', e => {
    e.preventDefault();
    if (e.target.id === 'own') {
      if (!G.addDeed(s, { name: $('own-name').value, kind: $('own-kind').value, size: +$('own-size').value }).ok) return toast('Bitte gib der Tat einen Namen.');
      $('own-name').value = ''; save(); draw(); toast('Tat hinzugefügt.');
    } else {
      let x = null; try { x = G.parseSave(new TextDecoder().decode(Uint8Array.from(atob($('code').value.trim()), c => c.charCodeAt(0))), Date.now()); } catch { /* unten */ }
      if (!x) return toast('Dieser Code ist nicht vollständig. Dein Spielstand bleibt, wie er ist.');
      open('sure', { text: 'Diesen Spielstand laden? Der jetzige wird ersetzt.', yes: 'loadYes', save: x });
    }
  });
  dlg.addEventListener('close', () => { if (modal && !dlg.open) { if (modal.k === 'rest') G.snooze(s); modal = null; draw(); } });
  dlg.addEventListener('click', e => { if (e.target === dlg && modal?.k !== 'rest') { close(); draw(); } });
  addEventListener('storage', e => { if (e.key === KEY && e.newValue) { s = G.load(e.newValue, Date.now()); close(); draw(); } });
  addEventListener('pagehide', save);
  document.addEventListener('visibilitychange', () => document.hidden ? save() : beat());
  if (s.pending) open('pending'); else draw(true);
  Tiefe.start($('view'));
  // Einmal erlaubt: Das iPhone will trotzdem bei jedem Start ein Tippen, also nehmen wir das erste, egal wohin.
  if (geneigt) document.addEventListener('click', () => Tiefe.neigen(), { once: true });
  setInterval(beat, 500);
  self.claude?.hot?.snapshot?.(() => ({ s: JSON.stringify(s), view }));
}
const newLook = id => G.lookOf(id, s.lv[id]) > G.lookOf(id, s.lv[id] - 1);
function beat() {
  if (document.hidden) return;
  const now = Date.now(), was = s.build;
  G.tick(s, now); G.playTick(s, now); drawTop();
  if (was && !s.build) { toast(newLook(was.id) ? `${label[was.id]} erstrahlt in neuem Glanz!` : `${label[was.id]} ist fertig.`); if (!['army', 'pending', 'turm'].includes(modal?.k)) draw(); else { const m = modal; modal = null; draw(); modal = m; } if (newLook(was.id)) $('view').querySelector(`.b-${was.id}`)?.classList.add('auf'); }
  if (s.build) {
    const { start, end } = s.build;
    for (const e of document.querySelectorAll('#left')) e.textContent = dur(Math.max(0, end - now));
    for (const e of document.querySelectorAll('#prog')) e.style.width = `${Math.min(100, 100 * (now - start) / (end - start))}%`;
  }
  if (modal?.k === 'pending' && $('clock')) { const l = G.timeLeft(s, now); $('clock').textContent = clock(l); if (!l) $('done').disabled = false; }
  if (G.needsRest(s) && !modal) open('rest');
  if (now - last > 1e4) { last = now; save(); }
}
const hot = self.claude?.hot;
hot?.ready ? hot.ready(start) : start(hot?.data);
if ('serviceWorker' in navigator && location.protocol.startsWith('http')) navigator.serviceWorker.register('sw.js').catch(() => { /* z. B. in eingebetteten Seiten nicht erlaubt */ });
