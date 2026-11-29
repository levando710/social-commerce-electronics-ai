import { ICONS } from './icons.js';
import './Icon.css';

/**
 * <Icon name="heart" size="xs|sm|md|lg" title="…" /> — the colour follows the surrounding text colour.
 * Without a title the icon is decorative and hidden from screen readers.
 */
export default function Icon({ name, size = 'md', title, className = '' }) {
  const markup = ICONS[name];
  if (markup === undefined) {
    if (import.meta.env.DEV) console.warn(`Icon: unknown name "${name}"`);
    return null;
  }
  return (
    <svg
      className={`ui-icon ui-icon--${size} ${className}`.trim()}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden={title ? undefined : true}
      aria-label={title}
      role={title ? 'img' : undefined}
      focusable="false"
      dangerouslySetInnerHTML={{ __html: markup }}
    />
  );
}
