/** The line under a found or suggested person: what we share, else where they are, else their rating. */
export function peopleContext(person) {
  const shared = [
    person.mutualFriendCount > 0 && `${person.mutualFriendCount} bạn chung`,
    person.sharedGroupCount > 0 && `${person.sharedGroupCount} nhóm chung`,
  ].filter(Boolean);
  if (shared.length) return shared.join(' · ');
  if (person.isFollowedBy) return 'Đang theo dõi bạn';
  if (person.sameArea) return 'Cùng khu vực';
  if (person.location) return person.location;
  return person.ratingAvg > 0 ? `★ ${Number(person.ratingAvg).toFixed(1)}` : 'Chưa có đánh giá';
}
