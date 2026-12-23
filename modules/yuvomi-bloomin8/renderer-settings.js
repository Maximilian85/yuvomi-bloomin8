// Public configuration only. Session credentials and display pairing never enter drafts.
export const cards = {
  calendar: ['showCalendar', 'Kalender', 'calendar'],
  routine: ['kidsRoutine', 'Mein Tag', 'steps'],
  game: ['showGame', 'Suchspiel', 'search'],
  learning: ['showLearning', 'Englisch', 'book'],
  weather: ['showWeather', 'Wetter', 'sun'],
  tasks: ['showTasks', 'Aufgaben', 'check'],
  birthdays: ['showBirthdays', 'Geburtstage', 'cake'],
  notes: ['showNotes', 'Familiennotiz', 'note'],
  timetable: ['showTimetable', 'Dienstplan', 'clock'],
  motif: ['showDailyMotif', 'Motiv des Tages', 'star'],
  photo: ['showPhoto', 'Immich-Foto', 'photo']
};

const flags = Object.values(cards).map(([key]) => key);
export const defaults = {
  ...Object.fromEntries(flags.map(key => [key, false])),
  template: 'family', mode: 'dashboard', theme: 'paper', orientation: 'landscape',
  showCalendar: true, showClock: true, showAllDay: true, showTomorrow: false, gameAction: true, showBattery: true,
  smartCalendar: false, whiteBackground: false, gameYesterday: true, gameOccasions: true,
  calendarFontScale: 'normal', calendarLimit: 5, imageQuality: 90,
  intervalMinutes: 30, nightEnabled: true, nightStart: 21, nightEnd: 6,
  widgetOrder: Object.keys(cards), routine: ['brush', 'eat', 'dress', 'bag', 'shoes'],
  kidsLabels: true, gameLevel: 'normal', note: '', showClothing: false,
  learningTopic: 'mixed', learningInterval: 'daily', learningLanguage: 'both',
  learningCount: 1, learningSize: 'normal', motifCategory: 'mixed',
  photoInterval: 'daily', photoFit: 'cover', photoGrayscale: false, rotationMinutes: 60
};

export function rendererSettings(raw) {
  const clean = {};
  for (const [k, fallback] of Object.entries(defaults)) {
    const value = raw?.[k];
    clean[k] = (Array.isArray(fallback) ? Array.isArray(value) : typeof value === typeof fallback)
      ? value : fallback;
  }
  clean.widgetOrder = [...new Set([...clean.widgetOrder, ...Object.keys(cards)])]
    .filter(key => Object.hasOwn(cards, key));
  if (clean.template === 'kids' && raw?.smartCalendar === undefined) clean.smartCalendar = true;
  return clean;
}

export const themes = {
  paper: ['Papier', '#e1e9db', '#245051'], ocean: ['Ozean', '#bbdfef', '#184a91'],
  forest: ['Wald', '#d2e8b3', '#217944'], sunny: ['Sonne', '#ffdd6e', '#94431e'],
  berry: ['Beere', '#f7cbda', '#95325c'], kids: ['Kinderwelt', '#ffe28b', '#1d8692'],
  mono: ['Schwarzweiß', '#ececec', '#252525']
};
export const presets = {
  family: ['Familie', 'Kalender, Geburtstage und das Wort des Tages', 'home', 'forest', ['calendar', 'birthdays', 'learning']],
  kids: ['Kinder', 'Drei Tage im Blick, Suchspiel, Tagesablauf und Englisch', 'star', 'kids', ['calendar', 'routine', 'game', 'learning']],
  minimal: ['Kalender', 'Nur die Termine in großer Schrift', 'calendar', 'paper', ['calendar']],
  'photo-focus': ['Fotos', 'Kalender und ein Bild aus Yuvomi', 'photo', 'ocean', ['calendar', 'photo']]
};

export function preset(state, id) {
  const [, , , theme, visible] = presets[id];
  const next = { ...state, template: id, theme, mode: 'dashboard',
    smartCalendar: id === 'kids' || id === 'family', showTomorrow: id === 'family',
    calendarFontScale: id === 'minimal' ? 'large' : 'normal',
    learningCount: id === 'kids' ? 3 : 1, widgetOrder: Object.keys(cards) };
  for (const [key, [field]] of Object.entries(cards)) next[field] = visible.includes(key);
  return next;
}

export const steps = {
  wake: 'Aufstehen', brush: 'Zähne putzen', eat: 'Frühstück', bag: 'Packen',
  school: 'Schule', play: 'Spielen', apple: 'Pause', home: 'Zu Hause', read: 'Lesen',
  wash: 'Baden', sleep: 'Schlafen', dress: 'Anziehen', shoes: 'Schuhe', drink: 'Trinken'
};
export const topics = { mixed: 'Gemischt', animals: 'Tiere', vehicles: 'Fahrzeuge', food: 'Essen',
  colors: 'Farben', nature: 'Natur', fantasy: 'Fantasie', clothes: 'Kleidung', home: 'Alltag' };
