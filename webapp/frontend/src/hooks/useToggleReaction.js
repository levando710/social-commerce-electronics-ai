import { useLocation, useNavigate } from 'react-router-dom';
import { ApiError } from '../api/client.js';
import { react, unreact } from '../api/reactions.js';
import { useAuth } from '../context/AuthContext.jsx';
import { useToast } from '../context/ToastContext.jsx';
import { patchPost } from '../postStore.js';
import { usePostState } from './usePostState.js';

// Posts with a request on the way. Shared by every view of a post, so none of them can send a second one.
const inFlight = new Set();

/**
 * Heart of one post: the values to show and the toggle. The change is applied at once to every view and
 * cached list (patchPost), then replaced by the server's answer, or rolled back if the request fails.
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
    if (inFlight.has(id)) return;
    inFlight.add(id);
    const next = !isReacted;
    patchPost(id, { isReacted: next, reactionCount: Math.max(0, reactionCount + (next ? 1 : -1)) });
    try {
      const state = await (next ? react(id) : unreact(id));
      patchPost(id, { isReacted: state.isReacted, reactionCount: state.reactionCount });
    } catch (e) {
      patchPost(id, { isReacted, reactionCount });
      // A network failure has no server message of its own.
      toast.error(e instanceof ApiError ? e : new Error('Không thả tim được. Kiểm tra kết nối mạng rồi thử lại.'));
    } finally {
      inFlight.delete(id);
    }
  };

  return { isReacted, reactionCount, onToggleReaction };
}
