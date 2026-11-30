// One place for post state that several views show at once (card, shared card, post overlay, cached lists):
// the memory of the cursor lists, and a small publish/subscribe for per-post changes.

/** Cursor lists (feed, group feed, timeline…): loaded items, cursor and scroll position, by cache key. */
export const listCache = new Map();

/**
 * Throws away the cached items of the lists whose key starts with prefix (e.g. after a post was created, edited
 * or deleted). What stays is where the reader was, so that Back can load fresh items and return to that place.
 */
export function invalidateLists(prefix = '') {
  [...listCache].filter(([k]) => k.startsWith(prefix)).forEach(([k, entry]) => {
    const { items, count, locationKey, loadedAt, scrollY } = entry;
    listCache.set(k, { stale: true, count: items?.length ?? count ?? 0, locationKey, loadedAt, scrollY });
  });
}

const listeners = new Set();

export function subscribePosts(listener) {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

/** patch: an object, or a function (current values) => object for relative changes such as counters. */
export const applyPatch = (current, patch) => ({
  ...current,
  ...(typeof patch === 'function' ? patch(current) : patch),
});

/** Patches every post item with this id; returns the same array when none matches. */
export function patchItems(items, postId, patch) {
  // `commentCount` tells posts apart from other cursor items (notifications also have ids).
  const matches = (it) => it.id === postId && it.commentCount !== undefined;
  if (!items?.some(matches)) return items;
  return items.map((it) => (matches(it) ? applyPatch(it, patch) : it));
}

/** Applies a change of one post to the cached lists and to every mounted view of it. */
export function patchPost(postId, patch) {
  listCache.forEach((entry) => {
    if (entry.items) entry.items = patchItems(entry.items, postId, patch);
  });
  listeners.forEach((listener) => listener(postId, patch));
}
