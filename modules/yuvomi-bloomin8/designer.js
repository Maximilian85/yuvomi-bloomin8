import { cards, defaults, themes, topics, steps, preset, presets, rendererSettings } from './renderer-settings.js';
import { el, icon, button, mini, pressed, sketch, call } from './studio-ui.js';

const previous = 'yuvomi-bloomin8-designer-v2';
const tabs = { layout: 'Layout', widgets: 'Inhalte', children: 'Kinder', device: 'Rahmen' };
const includesPhoto = s => s.showPhoto || s.mode !== 'dashboard';

export function mountDesigner(container, { signal, sheet, user } = {}) {
  const root = el('div', 'b8-studio');
  if (sheet) {
    const css = el('link');
    css.rel = 'stylesheet';
    css.href = new URL('./style.css', import.meta.url).href;
    root.append(css);
  }
  const key = 'b8-draft-v3-' + (user?.id ?? 'local');
  const controller = new AbortController();
  const stopped = () => controller.signal.aborted || !container.contains(root);
  let page = 'layout', state = rendererSettings(defaults), server = null, busy = false;
  let timer, pending, valid = false, hint = [], changed = false, ticket = 0;
  let selected = 'calendar', dragged;
  const header = el('div', 'b8-header');
  const info = el('div');
  const status = el('div', 'b8-status');
  const title = el(sheet ? 'h3' : 'h2', '', 'Rahmen gestalten');
  const publish = button('Für Rahmen speichern', () => save(), 'send', 'b8-primary');
  info.append(title, status);
  header.append(info, publish);
  const message = el('div', 'b8-message');
  message.setAttribute('role', 'status');
  const columns = el('div', 'b8-columns');
  const edit = el('div', 'b8-edit');
  const nav = el('div', 'b8-nav');
  const fields = el('div', 'b8-fields');
  const preview = el('section', 'b8-preview');
  const meta = el('div', 'b8-preview-head');
  const refresh = mini('refresh', 'Vorschau aktualisieren', () => update(0));
  const expand = mini('expand', 'Große Vorschau', () => zoom.showModal());
  const label = el('strong', '', 'Vorschau');
  const dimensions = el('span', 'b8-muted');
  meta.append(label, dimensions, refresh, expand);
  const frame = el('div', 'b8-frame');
  const caption = el('p', 'b8-caption');
  caption.setAttribute('role', 'status');
  const actions = el('div', 'b8-actions');
  const undo = button('Änderungen verwerfen', () => {
    state = rendererSettings(server?.settings || defaults);
    changed = false;
    note('');
    show(page);
    update(0);
  }, 'back', 'b8-flat');
  const solve = button('Lösung zeigen', () => solution(), 'search');
  const zoom = el('dialog', 'b8-zoom');
  zoom.setAttribute('aria-label', 'Gerätebild');
  const large = el('div', 'b8-large');
  zoom.append(mini('close', 'Schließen', () => zoom.close()), large);
  actions.append(solve, undo);
  preview.append(meta, frame, caption, actions);
  edit.append(nav, fields);
  columns.append(edit, preview);
  root.append(header, message, columns, zoom);
  container.replaceChildren(root);
  function cleanup() {
    clearTimeout(timer);
    pending?.abort();
    controller.abort();
    observer.disconnect();
    zoom.close();
    frame.replaceChildren();
    large.replaceChildren();
  }
  const observer = new MutationObserver(() => {
    if (!root.isConnected) cleanup();
  });
  // Settings sheets have no router signal.
  observer.observe(document.body, { childList: true, subtree: true });
  signal?.addEventListener('abort', cleanup, { once: true });
  if (signal?.aborted) return cleanup();

  function note(value, error = false) {
    message.textContent = value;
    message.classList.toggle('b8-error', error);
  }
  function controls() {
    status.textContent = busy ? 'Verbindung läuft …' : !server ? 'Lokaler Entwurf' :
      !server.writable ? 'Nur Lesen' : changed ? 'Ungespeicherte Änderungen' : 'Im Relay gespeichert';
    status.classList.toggle('b8-connected', !!server && !changed);
    publish.disabled = busy || !changed || !valid || !server?.writable || (includesPhoto(state) && !server.paired);
    undo.hidden = !changed;
    fields.inert = busy;
    nav.inert = busy;
    undo.disabled = refresh.disabled = busy;
    expand.disabled = !valid;
    solve.hidden = !hint.length || !valid;
  }
  function solution() {
    const shown = frame.querySelector('.b8-marker');
    for (const host of [frame, large]) {
      host.querySelectorAll('.b8-marker').forEach(node => node.remove());
      if (!shown) hint.forEach(([x, y], i) => {
        const mark = el('span', 'b8-marker', i+1);
        mark.style.left = x+'%';
        mark.style.top = y+'%';
        host.append(mark);
      });
    }
    solve.lastElementChild.textContent = shown ? 'Lösung zeigen' : hint.length+' gefunden · Ausblenden';
  }
  function update(delay = 380) {
    const requestId = ++ticket;
    clearTimeout(timer);
    pending?.abort();
    valid = false;
    hint = [];
    solve.lastElementChild.textContent = 'Lösung zeigen';
    frame.querySelectorAll('.b8-marker').forEach(node => node.remove());
    controls();
    dimensions.textContent = state.orientation === 'landscape' ? '1600 × 1200' : '1200 × 1600';
    preview.classList.toggle('b8-portrait', state.orientation === 'portrait');
    if (!server) {
      frame.replaceChildren(sketch(state));
      caption.textContent = 'Lokale Skizze. Die Bildvorschau braucht das Relay.';
      return;
    }
    frame.classList.add('b8-wait');
    caption.textContent = 'Bild wird berechnet …';
    timer = setTimeout(async () => {
      pending = new AbortController();
      try {
        const { src, hints } = await call('preview', {
          method: 'POST', state, csrf: server.csrf, signal: pending.signal
        });
        if (stopped() || requestId !== ticket) return;
        const img = el('img');
        img.alt = 'Vorschau des BLOOMIN8-Bildes';
        img.src = src;
        await img.decode();
        if (stopped() || requestId !== ticket) return;
        frame.replaceChildren(img);
        large.replaceChildren(img.cloneNode());
        hint = hints.solution || [];
        valid = true;
        const days = { tomorrow: 'Morgen', dayAfter: 'Übermorgen' };
        const errors = (hints.warnings || []).map(k => days[k] || cards[k]?.[1] || k);
        caption.textContent = errors.length ? 'Bitte Zugriff prüfen · ' + errors.join(', ') :
          changed ? 'Entwurf mit aktuellen Daten. Noch nicht am Rahmen aktiv.' :
          'Aktuelle Berechnung für den Rahmen. Das Display aktualisiert sich beim Abruf.';
        frame.classList.remove('b8-wait');
      } catch (e) {
        if (requestId !== ticket || stopped()) return;
        frame.replaceChildren(el('div', 'b8-empty', e.message));
        caption.textContent = 'Vorschau nicht verfügbar. Einstellungen prüfen.';
        frame.classList.remove('b8-wait');
      } finally {
        if (!stopped() && requestId === ticket) controls();
      }
    }, delay);
  }
  function change(patch, redraw = false) {
    state = { ...state, ...patch };
    changed = JSON.stringify(state) !== JSON.stringify(rendererSettings(server?.settings || defaults));
    note('');
    if (redraw) show(page);
    update();
  }
  async function connect() {
    if (changed && !window.confirm('Ungespeicherte Änderungen durch die gespeicherte Version ersetzen?')) return;
    busy = true;
    controls();
    try {
      const result = await call('settings', { signal: controller.signal });
      if (stopped()) return;
      if (result.settings?.smartCalendar === undefined || !result.csrf || !result.device || !result.revision) {
        throw new Error('Bitte zuerst den Relay auf Version 2.1 aktualisieren und die Seite neu laden.');
      }
      server = result;
      state = rendererSettings(result.settings);
      changed = false;
      note('');
    } catch (e) {
      if (!stopped()) {
        server = null;
        note(e.message, true);
      }
    } finally {
      if (!stopped()) {
        busy = false;
        show(page);
        update(0);
      }
    }
  }
  async function save() {
    if (publish.disabled) return;
    busy = true;
    controls();
    try {
      const result = await call('settings', { method: 'PUT', state, csrf: server.csrf,
        revision: server.revision, signal: controller.signal });
      if (stopped()) return;
      server.settings = result.settings;
      server.revision = result.revision;
      changed = false;
      note('Gespeichert. Der Rahmen übernimmt das Bild beim nächsten regulären Abruf.');
    } catch (e) {
      if (!stopped()) note(e.message, true);
    } finally {
      if (!stopped()) {
        busy = false;
        controls();
      }
    }
  }
  async function pair(code) {
    const remove = code === null;
    if (!window.confirm(remove ? 'Lokale Kopplung entfernen? Den Gerätezugriff anschließend in Yuvomi widerrufen.' :
      'Nur einen Code für ein eigenes BLOOMIN8-Display verwenden. Yuvomi trennt ein zuvor mit diesem Display gekoppeltes Gerät. Fortfahren?')) return;
    busy = true;
    controls();
    try {
      const result = await call('display', { method: remove ? 'DELETE' : 'POST',
        state: remove ? undefined : { code }, csrf: server.csrf, signal: controller.signal });
      if (stopped()) return;
      server.paired = result.paired;
      note(remove ? 'Lokale Kopplung entfernt.' : 'Yuvomi-Display gekoppelt.');
    } catch (e) {
      if (!stopped()) note(e.message, true);
    } finally {
      if (!stopped()) {
        busy = false;
        show(page);
        update(0);
      }
    }
  }

  function section(title, help) {
    const box = el('section', 'b8-box');
    box.append(el('h4', '', title));
    if (help) box.append(el('p', 'b8-muted', help));
    fields.append(box);
    return box;
  }
  function control(key, title, choices, redraw = false) {
    const wrap = el('label', 'b8-field');
    const toggle = typeof state[key] === 'boolean';
    const input = el(choices && !Array.isArray(choices) ? 'select' : 'input');
    const number = typeof state[key] === 'number';
    if (toggle) {
      input.type = 'checkbox';
      input.checked = state[key];
    } else if (Array.isArray(choices)) {
      input.type = 'number';
      [input.min, input.max] = choices;
    } else if (choices) {
      for (const [k, label] of Object.entries(choices)) input.add(new Option(label, k));
    } else {
      input.maxLength = 120;
      input.placeholder = 'Was ist heute wichtig?';
      wrap.classList.add('b8-stack');
    }
    if (!toggle) input.value = state[key];
    input.name = key;
    input.oninput = () => change({ [key]: toggle ? input.checked : number ? Number(input.value) : input.value }, redraw);
    wrap.append(el('span', '', title), input);
    return wrap;
  }
  function layout() {
    const options = section('Vorlage');
    for (const [id, [title, help, picture]] of Object.entries(presets)) {
      const b = button(title, () => change(preset(state, id), true), picture, 'b8-preset');
      b.lastElementChild.append(el('small', '', help));
      if (id === state.template) b.append(icon('check'));
      options.append(pressed(b, id === state.template));
    }
    const design = section('Darstellung');
    design.append(control('orientation', 'Ausrichtung', { landscape: 'Querformat', portrait: 'Hochformat' }));
    const colors = el('div', 'b8-colors');
    const name = el('span', 'b8-muted', themes[state.theme]?.[0]);
    for (const [id, [label, a, b]] of Object.entries(themes)) {
      const swatch = button(label, () => change({ theme: id }, true), null, 'b8-swatch');
      swatch.title = label;
      swatch.setAttribute('aria-label', label);
      swatch.style.background = 'linear-gradient(130deg,' + a + ' 50%,' + b + ' 50%)';
      colors.append(pressed(swatch, id === state.theme));
    }
    design.append(colors, name, control('whiteBackground', 'Weißer Hintergrund'));
    design.append(control('mode', 'Anzeige', { dashboard: 'Dashboard', photo: 'Foto im Vollbild', alternate: 'Im Wechsel' }, true));
    if (state.mode === 'alternate') design.append(control('rotationMinutes', 'Wechsel nach Minuten', [5, 1440]));
    if (includesPhoto(state)) photoControls();
    drafts();
  }
  function drafts() {
    const box = section('Entwürfe auf diesem Gerät', 'Lokale Kopien enthalten auch die Familiennotiz. Nur auf privaten Geräten sichern.');
    const buttons = el('div', 'b8-line');
    const store = button('Lokal sichern', () => {
      try {
        localStorage.setItem(key, JSON.stringify(state));
        note('Entwurf im Browser gespeichert.');
        show(page);
      } catch { note('Browser-Speicher nicht verfügbar.', true); }
    });
    buttons.append(store);
    try {
      const entry = localStorage.getItem(key) ? key : previous;
      const saved = localStorage.getItem(entry);
      if (saved) {
        buttons.append(button(entry === previous ? 'Alten Entwurf laden' : 'Laden', () => {
          try {
            const draft = rendererSettings(JSON.parse(saved));
            if (entry === previous) {
              draft.kidsRoutine = draft.template === 'kids' && draft.kidsRoutine;
              draft.showNotes = false;
            }
            change(draft, true);
            note('Entwurf geladen. Bitte alle Einstellungen vor der Übernahme prüfen.');
          } catch { note('Entwurf kann nicht geladen werden.', true); }
        }));
        buttons.append(button('Löschen', () => {
          if (!window.confirm('Lokale Kopie löschen?')) return;
          localStorage.removeItem(entry);
          if (entry === previous) localStorage.removeItem(previous + '-renderer');
          show(page);
        }));
      }
    } catch { store.disabled = true; }
    box.append(buttons);
  }
  function photoControls() {
    const box = section('Fotos aus Yuvomi', !server?.paired ?
      'Im Bereich „Rahmen“ ein eigenes Yuvomi-Display koppeln und den Bildschirmschoner aktivieren.' :
      'Das Album wird in Yuvomi verwaltet. Bei Ausfall bleibt das Dashboard als Rückfallansicht.');
    box.append(control('photoFit', 'Zuschnitt', { cover: 'Füllend', contain: 'Ganzes Bild' }),
      control('photoInterval', 'Neues Foto', { daily: 'Täglich', hourly: 'Stündlich', 'every-pull': 'Je Intervall' }),
      control('photoGrayscale', 'Graustufen'));
  }

  function widgets() {
    const box = section('Inhalte ordnen', 'Von oben nach unten, im Querformat erst links, dann rechts. Mit den Pfeilen verschieben oder ziehen.');
    const active = state.widgetOrder.filter(id => state[cards[id][0]]);
    const inactive = state.widgetOrder.filter(id => !active.includes(id));
    function move(id, pos) {
      const order = active.filter(key => key !== id);
      order.splice(pos, 0, id);
      selected = id;
      change({ widgetOrder: order.concat(inactive) }, true);
    }
    for (const id of active.concat(inactive)) {
      const [key, title, picture] = cards[id];
      const index = active.indexOf(id);
      const row = el('div', 'b8-widget');
      const select = button(title, () => { selected = id; show(page); }, picture, 'b8-flat');
      row.append(pressed(select, selected === id));
      if (index >= 0) {
        const up = mini('up', title + ' nach oben', () => move(id, index-1));
        const down = mini('down', title + ' nach unten', () => move(id, index+1));
        up.disabled = index === 0;
        down.disabled = index === active.length - 1;
        row.append(up, down);
        row.draggable = true;
        row.ondragstart = e => { dragged = id; e.dataTransfer.setData('text/plain', id); };
        row.ondragend = () => { dragged = null; };
        row.ondragover = e => { if (dragged) e.preventDefault(); };
        row.ondrop = e => {
          if (!dragged) return;
          e.preventDefault();
          move(dragged, index);
          dragged = null;
        };
      }
      const toggle = control(key, title, undefined, true);
      toggle.classList.add('b8-toggle');
      toggle.oninput = () => { selected = id; show(page); };
      row.append(toggle);
      box.append(row);
      if (selected === id && state[key]) {
        const more = el('div', 'b8-more');
        if (id === 'calendar') {
          more.append(control('calendarLimit', 'Termine insgesamt', [1, 5]),
            control('calendarFontScale', 'Schrift', { compact: 'Kompakt', normal: 'Normal', large: 'Groß' }),
            control('showAllDay', 'Ganztägige Termine'),
            control('smartCalendar', 'Automatisch bis übermorgen', undefined, true));
          if (state.smartCalendar) {
            more.append(el('p', 'b8-muted', 'Freie Zeilen zeigen die nächsten Tage. Ab 18 Uhr steht morgen im Fokus. Noch anstehende Termine von heute behalten ihren Platz.'));
          } else {
            more.append(control('showTomorrow', 'Bei Platz auch morgen'));
          }
        } else if (id === 'notes') {
          more.append(control('note', 'Notiz · bis 120 Zeichen'));
        } else if (id === 'weather') {
          more.append(control('showClothing', 'Kleidungstipp'));
        } else if (['routine', 'motif', 'game', 'learning'].includes(id)) {
          more.append(button('In Kinder bearbeiten', () => show('children')));
        } else if (id === 'photo') {
          more.append(button('Fotoeinstellungen', () => show('layout')));
        } else {
          more.append(el('p', 'b8-muted', {
            tasks: 'Offene und laufende Aufgaben für heute, überfällige und undatierte Aufgaben.',
            timetable: 'Heutige Dienste aus Yuvomi. Freie Tage werden übersprungen.',
            birthdays: 'Die nächsten Geburtstage aus Yuvomi.'
          }[id]));
        }
        box.append(more);
      }
    }
  }
  function children() {
    const game = section('Suche des Tages', 'Zählt nur die Figuren in der Landschaft. Die heutigen Treffer zeigt „Lösung zeigen“ im Modul. Das Bild wechselt täglich.');
    game.append(control('showGame', 'Suchspiel', undefined, true));
    if (state.showGame) game.append(control('gameLevel', 'Stufe', {
      easy: 'Leicht · 7 Bilder', normal: 'Mittel · 15 Bilder', hard: 'Knifflig · 30 Bilder'
    }));
    if (state.showGame) game.append(control('gameAction', 'Mitmachidee zum Zählen'),
      control('gameYesterday', 'Lösung von gestern'),
      control('gameOccasions', 'Festtagsbilder'),
      el('p', 'b8-muted', 'Kleine Überraschungen zu Weihnachten, Ostern und an Geburtstagen aus dem eingeblendeten Kalender oder Geburtstagsbereich.'));
    const routine = section('Mein Tag', 'Die Reihenfolge der ausgewählten Bilder bestimmt den Ablauf.');
    routine.append(control('kidsRoutine', 'Bilderfolge', undefined, true));
    if (state.kidsRoutine) {
      const list = el('div', 'b8-line');
      for (const [id, label] of Object.entries(steps)) {
        const i = state.routine.indexOf(id);
        const b = button((i < 0 ? '' : (i+1)+' · ') + label, () => {
          const values = i < 0 ? [...state.routine, id] : state.routine.filter(k => k !== id);
          change({ routine: values }, true);
        }, null, 'b8-step');
        b.disabled = i === -1 ? state.routine.length >= 6 : state.routine.length === 1;
        list.append(pressed(b, i >= 0));
      }
      routine.append(list, control('kidsLabels', 'Text unter den Bildern'));
    }
    const learn = section('Englisch entdecken');
    learn.append(control('showLearning', 'Wortschatz', undefined, true));
    if (state.showLearning) learn.append(control('learningTopic', 'Thema', topics),
      control('learningCount', 'Wörter', [1, 3]),
      control('learningLanguage', 'Sprache', { both: 'Deutsch + Englisch', english: 'Nur Englisch' }),
      control('learningInterval', 'Wechsel', { daily: 'Täglich', weekly: 'Montags' }),
      control('learningSize', 'Schrift', { normal: 'Normal', large: 'Groß' }));
    const friend = section('Täglicher Gast');
    friend.append(control('showDailyMotif', 'Motiv des Tages', undefined, true));
    if (state.showDailyMotif) friend.append(control('motifCategory', 'Motivwelt', {
      mixed: 'Gemischt', animals: 'Tiere', vehicles: 'Fahrzeuge', fantasy: 'Fantasie'
    }));
  }
  function device() {
    const d = server?.device;
    const box = section('Letzte Meldung', 'Status seit dem letzten Relay-Start. Ein schlafender Rahmen holt Änderungen beim nächsten Abruf.');
    if (d) {
      const time = raw => raw ? new Date(raw).toLocaleString('de-DE', {
        timeZone: d.timezone, day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit'
      }) : '–';
      for (const [name, value] of [
        ['Letzter Abruf', time(d.lastPull)], ['Nächster Abruf', time(d.nextWake)],
        ['Rückmeldung', d.lastSignal ? (d.success ? 'OK · ' : 'Fehler · ')+time(d.lastSignal) : '–'],
        ['Akku', d.battery != null ? d.battery + ' %' : '–']
      ]) {
        const row = el('div', 'b8-field');
        row.append(el('span', '', name), el('strong', '', value));
        box.append(row);
      }
    }
    box.append(button('Vom Relay neu laden', connect, 'refresh'));
    const timing = section('Aktualisierung', d?.timezone || 'Europe/Berlin');
    timing.append(control('intervalMinutes', 'Abstand in Minuten', [5, 1440]),
      control('nightEnabled', 'Nachtpause', undefined, true));
    if (state.nightEnabled) timing.append(control('nightStart', 'Beginn · Uhr', [0, 23]), control('nightEnd', 'Ende · Uhr', [0, 23]));
    timing.append(control('imageQuality', 'JPEG-Qualität', [50, 95]), control('showClock', 'Zeit des Abrufs'), control('showBattery', 'Akkustand'));
    const photos = section('Immich über Yuvomi', 'Für Fotos ein eigenes Display in Yuvomi anlegen, den Bildschirmschoner dafür erlauben und hier den Einmalcode eingeben.');
    if (server?.paired) {
      photos.append(el('strong', '', 'Display lokal hinterlegt'));
      if (server.writable) photos.append(button('Kopplung entfernen', () => pair(null)));
    } else if (server?.writable) {
      const field = el('label', 'b8-field');
      const code = el('input');
      code.setAttribute('autocomplete', 'off');
      code.type = 'password';
      code.maxLength = 24;
      field.append(el('span', '', 'Einmalcode'), code);
      photos.append(field, button('Display koppeln', () => pair(code.value)));
    }
  }
  function show(id) {
    page = id;
    nav.replaceChildren();
    for (const [name, title] of Object.entries(tabs)) {
      const b = button(title, () => show(name), null, 'b8-tab');
      nav.append(pressed(b, name === page));
    }
    fields.replaceChildren();
    if (!server) fields.append(button('Mit Relay verbinden', connect, 'refresh'));
    ({ layout, widgets, children, device })[id]();
    controls();
  }
  show('layout');
  connect();
}
