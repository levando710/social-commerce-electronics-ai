import { useState } from 'react';
import { api } from '../../api/client.js';
import { useToast } from '../../context/ToastContext.jsx';
import { invalidateLists } from '../../postStore.js';
import Button from '../ui/Button.jsx';

// The server already has the wanted state (followed or unfollowed elsewhere): only the button was behind.
const ALREADY_THERE = { ALREADY_FOLLOWING: true, NOT_FOLLOWING: false };

/**
 * "Theo dõi" / "Đang theo dõi" for a person of a list. `person` needs id and isFollowing; `variant` is the look
 * while not following. `onChange(result)` runs after a change, also when the server already had the wanted state;
 * `result` is the follow answer, if there is one.
 */
export default function FollowButton({ person, variant = 'primary', onChange }) {
  const toast = useToast();
  const [following, setFollowing] = useState(person.isFollowing);
  // The list was loaded again with another answer: it wins over what this button remembers.
  const [loaded, setLoaded] = useState(person.isFollowing);
  if (person.isFollowing !== loaded) {
    setLoaded(person.isFollowing);
    setFollowing(person.isFollowing);
  }
  const [busy, setBusy] = useState(false);

  const settle = (next, result) => {
    invalidateLists(); // as on the profile page: the cached lists depend on whom I follow
    setFollowing(next);
    onChange?.(result);
  };

  const toggle = async () => {
    setBusy(true);
    try {
      if (following) {
        await api.del(`/users/${person.id}/follow`);
        settle(false);
        toast.push('Đã bỏ theo dõi');
      } else {
        const result = await api.post(`/users/${person.id}/follow`);
        settle(true, result);
        toast.push('Đã theo dõi');
      }
    } catch (e) {
      if (e.code in ALREADY_THERE) settle(ALREADY_THERE[e.code]);
      else toast.error(e);
    } finally {
      setBusy(false);
    }
  };

  return (
    <Button
      variant={following ? 'secondary' : variant} size="sm" icon={following ? 'user-check' : 'user-plus'}
      disabled={busy} onClick={toggle}
    >
      {following ? 'Đang theo dõi' : 'Theo dõi'}
    </Button>
  );
}
