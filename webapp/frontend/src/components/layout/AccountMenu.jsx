import { useState } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext.jsx';
import { useRealtime } from '../../context/RealtimeContext.jsx';
import EditProfileModal from '../profile/EditProfileModal.jsx';
import Avatar from '../ui/Avatar.jsx';
import PopoverMenu from '../ui/PopoverMenu.jsx';

/**
 * Avatar button that opens the account menu.
 * TODO(design): the design has no account menu; built from the popover menu of the profile screen (Q14).
 */
export default function AccountMenu() {
  const { user, isAdmin, logout } = useAuth();
  const { connected } = useRealtime();
  const navigate = useNavigate();
  const inAdmin = useLocation().pathname.startsWith('/admin');
  const [editing, setEditing] = useState(false);
  const status = connected ? 'Tài khoản · realtime đã kết nối' : 'Tài khoản · realtime chưa kết nối';
  return (
    <>
      <PopoverMenu
        label="Tài khoản"
        trigger={(props) => (
          <button type="button" className="ui-header__avatar" title={status} aria-label={status} {...props}>
            <Avatar user={user} />
          </button>
        )}
        items={[
          { id: 'profile', label: user.fullName, lead: <Avatar user={user} size={32} />, to: `/users/${user.id}` },
          { id: 'edit', label: 'Chỉnh sửa hồ sơ', icon: 'pencil', onSelect: () => setEditing(true) },
          // TODO(design): no gear icon in the design; reuse the icon of "Mật khẩu & bảo mật".
          { id: 'settings', label: 'Cài đặt', icon: 'lock', to: '/me?tab=security' },
          { id: 'posts', label: 'Bài đăng của tôi', icon: 'tag', to: '/my-posts' },
          { id: 'saved', label: 'Đã lưu', icon: 'bookmark', to: '/saved' },
          isAdmin && !inAdmin && { id: 'admin', label: 'Trang quản trị', icon: 'bar-chart', to: '/admin' },
          // TODO(design): the admin frame has no way back to the site; it sits in the account menu.
          inAdmin && { id: 'home', label: 'Về trang chủ', icon: 'home', to: '/' },
          {
            id: 'logout', label: 'Đăng xuất', icon: 'log-out',
            onSelect: async () => { await logout(); navigate('/'); },
          },
        ]}
      />
      {editing && <EditProfileModal onClose={() => setEditing(false)} />}
    </>
  );
}
