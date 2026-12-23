import { cards, steps, themes } from './renderer-settings.js';
import { dailyWords, wordPicture } from './learning.js';

const lines = {
  calendar: 'M6 3v4m12-4v4M3 10h18M4 5h16q1 0 1 1v14H3V6q0-1 1-1ZM8 14h2m4 0h2m-8 3h2',
  steps: 'M3 7l2 2 4-5m3 3h9M3 17l2 2 4-5m3 3h9',
  search: 'M16.5 16.5 22 22M19 11a8 8 0 1 1-16 0 8 8 0 1 1 16 0ZM8 11h6m-3-3v6',
  book: 'M12 6Q7 3 2 5v14q5-2 10 1 5-3 10-1V5q-5-2-10 1v14',
  sun: 'M17 12a5 5 0 1 1-10 0 5 5 0 1 1 10 0ZM12 1v2m0 18v2M1 12h2m18 0h2M4 4l1.5 1.5m13 13L20 20M4 20l1.5-1.5m13-13L20 4',
  cake: 'M3 21v-9h18v9ZM3 15q3 4 6 0 3 4 6 0 3 4 6 0M7 12V8m5 4V8m5 4V8M7 4v1m5-2v2m5-1v1',
  check: 'M4 12l5 5L20 6',
  note: 'M4 3v18h11l5-5V3H4Zm11 18v-6h5M8 8h8m-8 4h5',
  clock: 'M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0ZM12 6v6l4 2',
  star: 'm12 2 3 6.5 7 .9-5.3 5.1L18 22l-6-3.6L6 22l1.2-7.5L2 9.4l7-.9Z',
  photo: 'M3 4h18v16H3ZM3 17l5-5 4 4 4-6 5 6M8 8h.1',
  home: 'm2 11 10-9 10 9M5 9v12h5v-7h4v7h5V9',
  up: 'M12 20V4m-7 7 7-7 7 7', down: 'M12 4v16m-7-7 7 7 7-7',
  expand: 'M3 9V3h6m6 0h6v6m0 6v6h-6m-6 0H3v-6',
  refresh: 'M21 12a9 9 0 1 1-2-6l2 2m0-6v6h-6',
  frame: 'M2 4h20v14H2ZM8 21h8m-4-3v3',
  send: 'M3 3l19 9-19 9 3-9Zm3 9h15',
  close: 'M5 5l14 14m0-14L5 19',
  layout: 'M3 4h18v16H3ZM10 4v16m0-8h11',
  back: 'M3 10h12a5 5 0 0 1 0 10H9M9 4l-6 6 6 6'
};

export function el(tag, className = '', value) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (value !== undefined) node.textContent = value;
  return node;
}

export function icon(name) {
  const ns = 'http://www.w3.org/2000/svg';
  const svg = document.createElementNS(ns, 'svg');
  const path = document.createElementNS(ns, 'path');
  svg.setAttribute('viewBox', '0 0 24 24');
  svg.setAttribute('aria-hidden', 'true');
  path.setAttribute('d', lines[name]);
  svg.append(path);
  return svg;
}

export function button(label, fn, pict, cls = '') {
  const b = el('button', 'b8-btn ' + cls);
  b.type = 'button';
  if (pict) b.append(icon(pict));
  b.append(el('span', '', label));
  b.onclick = fn;
  return b;
}

export function mini(name, label, fn) {
  const b = button(label, fn, name, 'b8-mini');
  b.title = label;
  b.setAttribute('aria-label', label);
  return b;
}

export function pressed(b, active) {
  b.setAttribute('aria-pressed', String(active));
  return b;
}

// A schematic draft is useful before the Caddy route has been configured.
export function sketch(s) {
  const preview = el('div', 'b8-sketch');
  preview.style.backgroundColor = s.whiteBackground ? '#fff' : themes[s.theme]?.[1] || '#eee';
  preview.append(el('strong', '', 'Beispielansicht'));
  for (const id of s.widgetOrder) {
    const [field, title, symbol] = cards[id];
    if (!s[field]) continue;
    const line = el('div', 'b8-line');
    line.append(icon(symbol), el('strong', '', title));
    if (id === 'learning') {
      for (const word of dailyWords(s)) line.append(wordPicture(word), el('span', '', word[2]));
    } else if (id === 'routine') line.append(el('span', '', s.routine.map(k => steps[k]).join(' › ')));
    else if (id === 'game') line.append(el('span', '', 'Finde und zähle das Bild des Tages.'));
    else if (id === 'notes') line.append(el('span', '', s.note));
    else if (id === 'calendar') line.append(el('span', '', '09:30  ·  Besuch bei Oma'));
    preview.append(line);
  }
  return preview;
}

export async function call(path, { method = 'GET', state, csrf, revision, signal } = {}) {
  const controller = new AbortController();
  const cancel = () => controller.abort();
  const timeout = setTimeout(cancel, 18000);
  signal?.addEventListener('abort', cancel, { once: true });
  const headers = {};
  if (csrf) headers['X-B8-CSRF'] = csrf;
  if (revision) headers['If-Match'] = '"' + revision + '"';
  if (state) headers['Content-Type'] = 'application/json';
  try {
    if (signal?.aborted) throw new DOMException('Abbruch', 'AbortError');
    const res = await fetch('/api/extensions/yuvomi-bloomin8/' + path, {
      method, credentials: 'same-origin', redirect: 'error', cache: 'no-store', headers,
      body: state ? JSON.stringify(state) : undefined, signal: controller.signal
    });
    const type = res.headers.get('Content-Type') || '';
    if (res.ok && type.startsWith('image/jpeg') && path === 'preview') {
      const file = await res.blob();
      // Yuvomi allows data: and self for images, but no blob: URLs.
      const src = await new Promise((resolve, reject) => {
        const reader = new FileReader();
        reader.onload = () => resolve(reader.result);
        reader.onerror = reject;
        reader.readAsDataURL(file);
      });
      return { src, hints: JSON.parse(res.headers.get('X-B8-Preview') || '{}') };
    }
    if (!type.includes('application/json') || res.status === 404) {
      throw new Error('Relay nicht verbunden. Caddy-Route und Container prüfen.');
    }
    const result = await res.json();
    if (!res.ok) throw new Error(result.error || 'Relay-Anfrage fehlgeschlagen.');
    return result;
  } catch (e) {
    if (controller.signal.aborted && !signal?.aborted) throw new Error('Zeitüberschreitung beim Relay.');
    throw e;
  } finally {
    clearTimeout(timeout);
    signal?.removeEventListener('abort', cancel);
  }
}
