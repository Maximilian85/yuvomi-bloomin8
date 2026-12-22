import { mountDesigner } from './designer.js';

export function render(container, context) {
  if (context.section !== 'household') return;
  mountDesigner(container, { ...context, sheet: true });
}
