import { BRAND } from '../../brand.js';
import './Logo.css';

/** Text wordmark used by every header. TODO(design): the design draws a "TS" monogram; the owner asked for text. */
export default function Logo({ suffix }) {
  const [first, second] = BRAND.parts;
  return (
    <span className="ui-logo">
      {first}<span className="ui-logo__accent">{second}</span>{suffix && ` ${suffix}`}
    </span>
  );
}
