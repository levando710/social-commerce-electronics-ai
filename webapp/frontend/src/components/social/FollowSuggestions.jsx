import { Link } from 'react-router-dom';
import { api } from '../../api/client.js';
import { useAuth } from '../../context/AuthContext.jsx';
import { useLoad } from '../common.jsx';
import Button from '../ui/Button.jsx';
import FollowButton from './FollowButton.jsx';
import UserRow from './UserRow.jsx';
import { peopleContext } from './peopleContext.js';

const LIMIT = 3;

/** "Gợi ý theo dõi" of the feed's right column. Nothing for guests, or when there is nobody to show. */
export default function FollowSuggestions({ onFriendsChange }) {
  const { user } = useAuth();
  const res = useLoad(
    () => (user ? api.get('/users/suggestions', { size: LIMIT }) : Promise.resolve(null)),
    [user?.id],
  );
  if (!user || !res.data?.length) return null;
  return (
    <section className="ui-rail__section ui-rail__people">
      <div className="ui-rail__head">
        <h2 className="ui-rail__title">Gợi ý theo dõi</h2>
        <Button as={Link} to="/friends?tab=find" variant="ghost" size="sm">Xem tất cả</Button>
      </div>
      {res.data.map((person) => (
        <UserRow
          key={person.id} user={person} sub={peopleContext(person)}
          action={(
            <FollowButton
              person={person} variant="soft"
              // Only a follow that is answered with "not friends" surely leaves the friends as they were.
              onChange={(result) => { if (result?.isFriend !== false) onFriendsChange?.(); }}
            />
          )}
        />
      ))}
    </section>
  );
}
