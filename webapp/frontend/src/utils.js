export const CONDITIONS = {
  NEW: 'Mới',
  LIKE_NEW: 'Như mới',
  GOOD: 'Tốt',
  FAIR: 'Khá',
  POOR: 'Kém',
};

export const CONNECTIVITY = { wired: 'Có dây', wireless: 'Không dây' };

export const POST_STATUS = {
  AVAILABLE: 'Đang bán',
  SOLD: 'Đã bán',
  HIDDEN: 'Đã ẩn',
  REMOVED: 'Bị gỡ',
};

// All backend codes, worded as in the report dialog of the design where they mean the same (Q7).
export const REPORT_REASONS = {
  SCAM: 'Lừa đảo, yêu cầu đặt cọc',
  FAKE_INFO: 'Hàng giả / không đúng mô tả',
  PROHIBITED_ITEM: 'Hàng cấm',
  SPAM: 'Giá ảo, spam',
  HARASSMENT: 'Quấy rối, nội dung phản cảm',
  OTHER: 'Khác',
};

export const REPORT_TARGETS = {
  POST: 'bài đăng',
  COMMENT: 'bình luận',
  USER: 'người dùng',
  GROUP: 'nhóm',
  MESSAGE: 'tin nhắn',
};

export const REPORT_STATUS = {
  PENDING: { label: 'Chờ xử lý', tone: 'warning' },
  RESOLVED: { label: 'Đã xử lý', tone: 'success' },
  REJECTED: { label: 'Đã bỏ qua', tone: 'neutral' },
};

const GROUP_ROLES = { OWNER: 'Chủ nhóm', ADMIN: 'Quản trị viên', MEMBER: 'Thành viên' };

export function money(v) {
  if (v === null || v === undefined) return '';
  return Number(v).toLocaleString('vi-VN') + 'đ';
}

export function timeAgo(iso) {
  if (!iso) return '';
  const d = new Date(iso);
  const s = Math.floor((Date.now() - d.getTime()) / 1000);
  if (s < 60) return 'vừa xong';
  if (s < 3600) return Math.floor(s / 60) + ' phút trước';
  if (s < 86400) return Math.floor(s / 3600) + ' giờ trước';
  if (s < 86400 * 7) return Math.floor(s / 86400) + ' ngày trước';
  return d.toLocaleDateString('vi-VN');
}

/** Card meta, as in the design: "2 giờ" rather than "2 giờ trước". */
export function timeShort(iso) {
  return timeAgo(iso).replace(/ trước$/, '');
}

export function dateOnly(iso) {
  return iso ? new Date(iso).toLocaleDateString('vi-VN', { day: '2-digit', month: '2-digit', year: 'numeric' }) : '';
}

/** minhanh@gmail.com → m*****h@gmail.com */
export function maskEmail(email) {
  const [name, domain] = String(email).split('@');
  if (!domain) return email;
  return `${name[0]}*****${name.length > 1 ? name.at(-1) : ''}@${domain}`;
}

export function dateTime(iso) {
  return iso ? new Date(iso).toLocaleString('vi-VN') : '';
}

/** Mô tả thông báo — server chỉ trả type + data, client tự ghép câu (mục 7.14). */
export function notificationText(n) {
  const a = n.actor?.fullName || 'Quản trị viên';
  const d = n.data || {};
  switch (n.type) {
    case 'POST_COMMENTED': return `${a} bình luận bài "${d.postTitle}": ${d.commentExcerpt || ''}`;
    case 'COMMENT_REPLIED': return `${a} trả lời bình luận của bạn trong "${d.postTitle}": ${d.commentExcerpt || ''}`;
    case 'NEW_FOLLOWER': return `${a} đã theo dõi bạn${d.becameFriends ? ' — hai bạn đã là bạn bè' : ''}`;
    case 'RATING_RECEIVED': return `${a} đánh giá bạn ${d.stars} sao`;
    case 'GROUP_JOIN_REQUESTED': return `${a} xin vào nhóm "${d.groupName}"`;
    case 'GROUP_JOIN_APPROVED': return `Yêu cầu vào nhóm "${d.groupName}" đã được duyệt`;
    case 'GROUP_JOIN_REJECTED': return `Yêu cầu vào nhóm "${d.groupName}" bị từ chối`;
    case 'GROUP_ROLE_CHANGED': return `Vai trò của bạn trong "${d.groupName}" đổi thành ${GROUP_ROLES[d.role] || d.role}`;
    case 'GROUP_OWNERSHIP_TRANSFERRED': return `Bạn đã trở thành chủ nhóm "${d.groupName}"`;
    case 'GROUP_MEMBER_REMOVED': return `Bạn đã bị ${d.banned ? 'cấm khỏi' : 'xóa khỏi'} nhóm "${d.groupName}"`;
    case 'GROUP_POST_REMOVED': return `Bài "${d.postTitle}" bị gỡ khỏi nhóm "${d.groupName}"`;
    case 'POST_REMOVED_BY_ADMIN': return `Bài "${d.postTitle}" bị quản trị viên gỡ (${d.reason})`;
    case 'COMMENT_REMOVED_BY_ADMIN': return `Bình luận "${d.commentExcerpt}" bị quản trị viên gỡ (${d.reason})`;
    case 'REPORT_HANDLED': return `Báo cáo ${REPORT_TARGETS[d.targetType] || d.targetType} của bạn: ${(REPORT_STATUS[d.status]?.label || d.status).toLowerCase()}`;
    case 'POST_SHARED': return `${a} đã chia sẻ bài "${d.postTitle}" của bạn${d.groupName ? ` vào nhóm "${d.groupName}"` : ''}`;
    case 'GROUP_LOCKED': return `Nhóm "${d.groupName}" đã bị khóa`;
    case 'GROUP_UNLOCKED': return `Nhóm "${d.groupName}" đã được mở khóa`;
    default: return n.type;
  }
}

export function notificationLink(n) {
  switch (n.targetType) {
    case 'POST': return `/posts/${n.targetId}`;
    case 'USER': return `/users/${n.targetId}`;
    case 'GROUP': return `/groups/${n.targetId}`;
    case 'RATING': return n.actor ? `/users/${n.actor.id}` : null;
    case 'REPORT': return '/my-reports';
    default: return null;
  }
}
