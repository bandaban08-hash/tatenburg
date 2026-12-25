// Inhalte und Zahlen des Spiels. Hier lässt sich alles gefahrlos umbalancieren.
const MIN = 60e3, HOUR = 60 * MIN;

export const RES = { gold: 'Gold', holz: 'Holz', korn: 'Korn' };

export const BUILDINGS = {
  burg: { name: 'Burgfried', text: 'Das Herz deines Reichs. Erlaubt höhere Gebäude und fasst mehr Vorräte.', cost: { gold: 250, holz: 250 }, max: 6, seal: true },
  mine: { name: 'Goldmine', text: 'Fördert Gold, auch wenn du weg bist.', cost: { holz: 90, korn: 50 }, max: 7, makes: 'gold' },
  wald: { name: 'Sägewerk', text: 'Liefert Holz, auch wenn du weg bist.', cost: { gold: 80, korn: 50 }, max: 7, makes: 'holz' },
  hof: { name: 'Bauernhof', text: 'Erntet Korn, auch wenn du weg bist.', cost: { gold: 60, holz: 80 }, max: 7, makes: 'korn' },
  kaserne: { name: 'Kaserne', text: 'Bildet Truppen aus. Jede Stufe macht sie stärker und schafft Schlafplätze.', cost: { gold: 100, holz: 100 }, max: 7 },
  halle: { name: 'Heldenhalle', text: 'Hier wohnen deine Helden. Jede Stufe lässt mehr Truppen gleichzeitig ausrücken.', cost: { gold: 110, korn: 90 }, max: 7 },
};
// Ab diesen Stufen sieht ein Gebäude anders aus (Bilder: bilder/<id>-1 bis -4)
export const LOOK_AT = { burg: [1, 3, 5, 6], other: [1, 3, 5, 7] };
// Bauzeit bis Stufe 2, 3, 4 ...
export const BUILD_TIME = [0, 0, 20e3, 2 * MIN, 8 * MIN, 25 * MIN, HOUR, 2.5 * HOUR];

export const TROOPS = {
  speer: { name: 'Speerträger', beats: 'reiter', power: 10, cost: { gold: 6, holz: 4, korn: 8 } },
  bogen: { name: 'Bogenschützen', beats: 'speer', power: 10, cost: { gold: 6, holz: 10, korn: 4 } },
  reiter: { name: 'Reiter', beats: 'bogen', power: 12, cost: { gold: 12, holz: 2, korn: 11 } },
};

// type: Truppenart, als die der Gegner kämpft; null = von allem etwas
export const STAGES = [
  { name: 'Die Schlummertaste', text: 'Nur noch fünf Minuten, summt sie. Seit drei Stunden.', type: 'reiter', power: 120 },
  { name: 'Der Couchkobold', text: 'Er hat die Fernbedienung und gibt sie nicht her.', type: 'speer', power: 180 },
  { name: 'Die Krümelhorde', text: 'Chips von gestern. Und von vorgestern.', type: 'bogen', power: 260 },
  { name: 'Der Innere Schweinehund', text: 'Halb Schwein, halb Hund, ganz dagegen.', type: 'speer', power: 380, boss: true },
  { name: 'Die Pling-Krähen', text: 'Sie haben 99 neue Nachrichten. Keine ist wichtig.', type: 'bogen', power: 500 },
  { name: 'Der Wäscheberg', text: 'Er wächst, wenn niemand hinsieht.', type: 'reiter', power: 680 },
  { name: 'Die Scrollschlange', text: 'Sie hat kein Ende. Das ist ihr Trick.', type: 'speer', power: 900 },
  { name: 'Königin Morgen', text: 'Morgen ganz bestimmt, verspricht sie. Jeden Tag.', type: 'bogen', power: 1200, boss: true },
  { name: 'Die Grübelgeister', text: 'Hättest du damals nur etwas anderes gesagt.', type: 'reiter', power: 1500 },
  { name: 'Der Ausredenritter', text: 'Seine Rüstung besteht aus „eigentlich“.', type: 'speer', power: 1850 },
  { name: 'Die Mitternachtseule', text: 'Eine Folge geht noch, ruft sie um zwei Uhr.', type: 'bogen', power: 2250 },
  { name: 'Der Drache Irgendwann', text: 'Auf seinem Hort liegt alles, was du irgendwann mal machen wolltest.', type: null, power: 2700, boss: true },
];

export const HEROES = [
  { id: 'frida', name: 'Frida Federleicht', text: 'Angriff +10 %', attack: 0.10 },
  { id: 'bodo', name: 'Bodo der Bäcker', text: 'Erträge +15 %', yield: 0.15 },
  { id: 'selma', name: 'Selma Sturmtochter', text: 'Angriff +12 %', attack: 0.12 },
  { id: 'anton', name: 'Anton Ankerherz', text: 'Verluste −30 %', shield: 0.30 },
  { id: 'yara', name: 'Yara Weitblick', text: 'Erträge +20 %', yield: 0.20 },
  { id: 'theo', name: 'Theo Treu', text: 'Angriff +15 %', attack: 0.15 },
];

export const KINDS = { bewegung: 'Bewegung', kontakt: 'Kontakte', haushalt: 'Haushalt', draussen: 'Draußen', ruhe: 'Ruhe' };
export const SIZES = { 1: 'klein', 2: 'mittel', 3: 'groß' };

// size: Größe der Tat, sec: Timer, max: so oft pro Tag
export const DEEDS = [
  { id: 'kniebeugen', kind: 'bewegung', size: 1, sec: 25, max: 3, name: '10 Kniebeugen' },
  { id: 'hampel', kind: 'bewegung', size: 1, sec: 20, max: 3, name: '20 Hampelmänner' },
  { id: 'liege', kind: 'bewegung', size: 1, sec: 25, max: 3, name: '8 Liegestütze, gern auf den Knien' },
  { id: 'dehnen', kind: 'bewegung', size: 1, sec: 120, max: 3, name: '2 Minuten dehnen' },
  { id: 'runde', kind: 'bewegung', size: 2, sec: 300, max: 2, name: '5 Minuten Übungen deiner Wahl' },
  { id: 'training', kind: 'bewegung', size: 3, sec: 1200, max: 1, name: '20 Minuten Sport' },
  { id: 'nachricht', kind: 'kontakt', size: 1, max: 3, name: 'Jemandem etwas Nettes schreiben' },
  { id: 'danke', kind: 'kontakt', size: 2, max: 2, name: 'Dich bei jemandem richtig bedanken' },
  { id: 'anruf', kind: 'kontakt', size: 2, max: 2, name: 'Jemanden anrufen' },
  { id: 'altkontakt', kind: 'kontakt', size: 3, max: 2, name: 'Dich bei jemandem melden, von dem du lange nichts gehört hast' },
  { id: 'fuenf', kind: 'haushalt', size: 1, max: 3, name: '5 Dinge wegräumen' },
  { id: 'muell', kind: 'haushalt', size: 1, max: 1, name: 'Den Müll rausbringen' },
  { id: 'abwasch', kind: 'haushalt', size: 2, max: 2, name: 'Den Abwasch machen' },
  { id: 'aufgeschoben', kind: 'haushalt', size: 3, max: 2, name: 'Etwas erledigen, das du seit Wochen aufschiebst' },
  { id: 'luft', kind: 'draussen', size: 1, max: 3, name: '5 Minuten an die frische Luft' },
  { id: 'spazieren', kind: 'draussen', size: 2, max: 2, name: '15 Minuten spazieren, Handy in der Tasche' },
  { id: 'ausflug', kind: 'draussen', size: 3, max: 1, name: 'Eine Stunde draußen sein' },
  { id: 'wasser', kind: 'ruhe', size: 1, max: 3, name: 'Ein Glas Wasser trinken' },
  { id: 'atmen', kind: 'ruhe', size: 1, sec: 60, max: 3, name: '10 tiefe Atemzüge' },
  { id: 'lesen', kind: 'ruhe', size: 2, max: 2, name: '10 Seiten in einem Buch lesen' },
  { id: 'weglegen', kind: 'ruhe', size: 2, sec: 900, max: 2, name: '15 Minuten das Handy weglegen' },
];
export const BODY_LIMIT = 6;

export const OFFERS = {
  siegel: { name: 'Königssiegel', size: 2, tag: 'Unbezahlbar!', text: 'Für den Burgfried und die großen Bosse' },
  krieger: { name: 'Krieger-Paket', size: 1, tag: '−80 %*' },
  vorrat: { name: 'Mega-Vorrat', size: 1, tag: 'Bestes Angebot!' },
  sanduhr: { name: 'Goldene Sanduhr', size: 1, tag: 'Sofort fertig!', text: 'Beendet den laufenden Bau' },
  held: { name: 'Legendärer Held', size: 3, kind: 'kontakt', tag: 'LEGENDÄR', text: 'Kein Zufall: Du siehst vorher, wer kommt' },
};

export const PLAY_LIMIT = 20 * MIN, PLAY_RESET = 30 * MIN, SNOOZE = 5 * MIN;
export const TOWER_WINS = 3; // so viele Siege im Zahlenturm bringen pro Tag Beute
