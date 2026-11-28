import { NavLink } from 'react-router-dom';
import { api } from '../api/client.js';
import { Avatar, useLoad } from './common.jsx';
import { GroupAvatar } from './FeedPost.jsx';
import { useAuth } from '../context/AuthContext.jsx';

const itemClass = ({ isActive }) => 'item' + (isActive ? ' active' : '');

/** Thanh điều hướng bên trái dùng chung cho trang chủ và các trang cá nhân (bạn bè, đã lưu, bài của tôi…). */
export function MainNav({ showGroups = false }) {
  const { user, isAdmin } = useAuth();
  const groups = useLoad(
    () => (user && showGroups ? api.get('/groups', { joined: true, size: 10 }) : Promise.resolve(null)),
    [user?.id, showGroups],
  );
  return (
    <aside className="fb-side left">
      {user && <NavLink to={`/users/${user.id}`} className={itemClass}><Avatar user={user} />{user.fullName}</NavLink>}
      <NavLink to="/" end className={itemClass}><span className="icon">⌂</span>Trang chủ</NavLink>
      <NavLink to="/search" className={itemClass}><span className="icon">🔍</span>Tìm & lọc bài đăng</NavLink>
      <NavLink to="/assistant" className={itemClass}><span className="icon" aria-hidden="true">✦</span>Trợ lý mua sắm</NavLink>
      <NavLink to="/groups" className={itemClass}><span className="icon">👥</span>Nhóm</NavLink>
      {user && (
        <>
          <NavLink to="/friends" className={itemClass}><span className="icon">☺</span>Bạn bè</NavLink>
          <NavLink to="/saved" className={itemClass}><span className="icon">🔖</span>Đã lưu</NavLink>
          <NavLink to="/my-posts" className={itemClass}><span className="icon">▤</span>Bài đăng của tôi</NavLink>
          <NavLink to="/my-reports" className={itemClass}><span className="icon">⚑</span>Báo cáo của tôi</NavLink>
          <NavLink to="/me" className={itemClass}><span className="icon">⚙</span>Cài đặt tài khoản</NavLink>
        </>
      )}
      {isAdmin && <NavLink to="/admin" className={itemClass}><span className="icon">⚖</span>Trang quản trị</NavLink>}
      {groups.data?.items?.length > 0 && (
        <>
          <hr />
          <h4>Nhóm của bạn</h4>
          {groups.data.items.map((g) => (
            <NavLink key={g.id} to={`/groups/${g.id}`} className={itemClass}>
              <GroupAvatar group={g} size={36} />
              {g.name}
            </NavLink>
          ))}
        </>
      )}
    </aside>
  );
}

/** Bố cục 2 cột: thanh điều hướng chung bên trái + nội dung. */
export function NavPage({ children }) {
  return (
    <div className="fb-home nav-page">
      <MainNav />
      <section>{children}</section>
    </div>
  );
}
