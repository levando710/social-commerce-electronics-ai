import { useLocation, useNavigate } from 'react-router-dom';
import { ApiError } from '../api/client.js';
import { react, unreact } from '../api/reactions.js';
import { useAuth } from '../context/AuthContext.jsx';
import { useToast } from '../context/ToastContext.jsx';
import { patchPost } from '../postStore.js';
import { usePostState } from './usePostState.js';

// Posts with a request on the way: { wanted: what the last click asked for, confirmed: the last server state }.
// Shared by every view of a post, so none of them can send a second request next to the first.
const pending = new Map();

const shown = ({ wanted, confirmed }) => ({
  isReacted: wanted,
  reactionCount: Math.max(0, confirmed.reactionCount + Number(wanted) - Number(confirmed.isReacted)),
});

/**
 * Heart of one post: the values to show and the toggle. The change is applied at once to every view and
 * cached list (patchPost), then replaced by the server's answer, or rolled back to the last confirmed state if
 * the request fails. Clicks made while a request is on the way only change what is wanted; if that differs from
 * what was sent, one more request follows.
 * Guests are sent to the login page. `post` may be null while loading.
 */
export function useToggleReaction(post) {
  const { user, ready } = useAuth();
  const toast = useToast();
  const navigate = useNavigate();
  const location = useLocation();
  const { isReacted, reactionCount } = usePostState(post);

  const onToggleReaction = async () => {
    // TODO(design): the login dialog of flow 02 is used by the other actions; the heart keeps going to the login page.
    if (!user) {
      if (ready) navigate('/login', { state: { from: location.pathname + location.search } });
      return;
    }
    const id = post.id;
    const running = pending.get(id);
    if (running) {
      running.wanted = !isReacted;
      patchPost(id, shown(running));
      return;
    }
    const entry = { wanted: !isReacted, confirmed: { isReacted, reactionCount } };
    pending.set(id, entry);
    patchPost(id, shown(entry));
    try {
      let sent;
      do {
        sent = entry.wanted;
        const state = await (sent ? react(id) : unreact(id));
        entry.confirmed = { isReacted: state.isReacted, reactionCount: state.reactionCount };
      } while (entry.wanted !== sent && entry.wanted !== entry.confirmed.isReacted);
      patchPost(id, entry.confirmed);
    } catch (e) {
      patchPost(id, entry.confirmed);
      // A network failure has no server message of its own.
      toast.error(e instanceof ApiError ? e : new Error('Không thả tim được. Kiểm tra kết nối mạng rồi thử lại.'));
    } finally {
      pending.delete(id);
    }
  };

  return { isReacted, reactionCount, onToggleReaction };
}
