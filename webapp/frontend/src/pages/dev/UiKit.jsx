// Temporary development page (/__ui), only bundled in dev. Remove in WP17.
import Icon from '../../components/ui/Icon.jsx';
import { ICON_NAMES } from '../../components/ui/icons.js';
import './UiKit.css';

export default function UiKit() {
  return (
    <div className="ui-kit">
      <h2>Icons ({ICON_NAMES.length})</h2>
      <div className="ui-kit__icons" id="kit-icons">
        {ICON_NAMES.map((name) => (
          <figure key={name}>
            <Icon name={name} size="lg" />
            <figcaption>{name}</figcaption>
          </figure>
        ))}
        <figure className="ui-kit__danger">
          <Icon name="heart" size="lg" title="danger" />
          <figcaption>heart · danger</figcaption>
        </figure>
      </div>
    </div>
  );
}
