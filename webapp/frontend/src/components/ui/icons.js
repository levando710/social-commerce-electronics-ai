// Registry of the icons in src/assets/icons (24x24 grid, stroke 2, currentColor), keyed by file name.
// The files are static and part of the repository, so their markup is safe to inject.
// TODO(design): heart-filled is not in the design; it follows the rule of star-filled (Q9).
const files = import.meta.glob('../../assets/icons/*.svg', { query: '?raw', import: 'default', eager: true });

export const ICONS = Object.fromEntries(
  Object.entries(files).map(([path, svg]) => [
    path.slice(path.lastIndexOf('/') + 1, -'.svg'.length),
    svg.replace(/^[\s\S]*?<svg[^>]*>/, '').replace(/<\/svg>\s*$/, '').trim(),
  ]),
);

export const ICON_NAMES = Object.keys(ICONS).sort();
