import { useEffect, useState } from 'react';
import { applyPatch, subscribePosts } from '../postStore.js';

const pick = (post) => ({
  isSaved: !!post?.isSaved,
  commentCount: post?.commentCount ?? 0,
  isReacted: !!post?.isReacted,
  reactionCount: post?.reactionCount ?? 0,
});

/**
 * The changeable part of a post as this view should show it: starts from `post`, follows patchPost()
 * and starts over when the server values in `post` change. `post` may be null while loading.
 */
export function usePostState(post) {
  const source = pick(post);
  const key = [post?.id, ...Object.values(source)].join('|');
  const [state, setState] = useState({ key, values: source });
  if (state.key !== key) setState({ key, values: source });

  useEffect(() => subscribePosts((postId, patch) => {
    if (postId === post?.id) setState((s) => ({ ...s, values: applyPatch(s.values, patch) }));
  }), [post?.id]);

  return state.key === key ? state.values : source;
}
