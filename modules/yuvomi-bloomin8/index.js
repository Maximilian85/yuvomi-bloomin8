import { mountDesigner } from './designer.js';

export function render(container, context) {
  const toolbar = document.createElement('div');
  toolbar.className = 'page-toolbar';
  const title = document.createElement('h1');
  title.className = 'page-toolbar__title';
  title.textContent = 'BLOOMIN8';
  toolbar.append(title);
  const body = document.createElement('div');
  body.className = 'app-page__body';
  const section = document.createElement('section');
  section.className = 'page-section page-measure';
  body.append(section);
  container.replaceChildren(toolbar, body);
  mountDesigner(section, context);
}
