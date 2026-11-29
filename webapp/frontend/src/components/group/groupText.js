export const ROLE = { OWNER: 'Chủ nhóm', ADMIN: 'Quản trị viên', MEMBER: 'Thành viên' };
export const ROLE_TONE = { OWNER: 'ai', ADMIN: 'success', MEMBER: 'neutral' };
export const PRIVACY = { PUBLIC: 'Công khai', PRIVATE: 'Riêng tư' };

/** 12418 → "12,4K", as on the cards of the design. */
export function compactCount(n) {
  return n >= 1000 ? `${(n / 1000).toLocaleString('vi-VN', { maximumFractionDigits: 1 })}K` : String(n);
}
