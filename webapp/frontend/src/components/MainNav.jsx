import { useLocation } from 'react-router-dom';
import { api } from '../api/client.js';
import { useLoad } from './common.jsx';
import { useAuth } from '../context/AuthContext.jsx';
import { NavPageLayout } from './layout/PageLayouts.jsx';
import SideNav, { NavItem, SideNavSection } from './layout/SideNav.jsx';
import Avatar from './ui/Avatar.jsx';
import GroupAvatar from './ui/GroupAvatar.jsx';

/** Thanh điều hướng bên trái dùng chung cho trang chủ và các trang cá nhân (bạn bè, đã lưu, bài của tôi…). */
export function MainNav({ showGroups = false }) {
  const { user, isAdmin } = useAuth();
  const { pathname } = useLocation();
  const groups = useLoad(
    () => (user && showGroups ? api.get('/groups', { joined: true, size: 10 }) : Promise.resolve(null)),
    [user?.id, showGroups],
  );
  // TODO(backend): the "Nhóm" counter of the design has no data source, so no badge is shown.
  return (
    <SideNav aria-label="Lối đi">
      {user && <NavItem strong to={`/users/${user.id}`} lead={<Avatar user={user} size={32} />} label={user.fullName} />}
      {pathname !== '/' && <NavItem to="/" end icon="home" label="Bảng tin" />}
      {user && <NavItem to="/friends" icon="users" label="Bạn bè" />}
      <NavItem to="/groups" icon="users" label="Nhóm" />
      <NavItem to="/search" icon="shopping-bag" label="Chợ đồ cũ" />
      {user && (
        <>
          <NavItem to="/saved" icon="bookmark" label="Đã lưu" />
          <NavItem to="/my-posts" icon="tag" label="Bài đăng của tôi" />
        </>
      )}
      <NavItem to="/assistant" tone="ai" icon="sparkles" label="Chat với AI" />
      {user && (
        <>
          <NavItem to="/my-reports" icon="flag" label="Báo cáo của tôi" />
          {/* TODO(design): not in the design sidebar; kept from the previous navigation. */}
          <NavItem to="/me" icon="lock" label="Cài đặt tài khoản" />
        </>
      )}
      {isAdmin && <NavItem to="/admin" icon="bar-chart" label="Trang quản trị" />}
      {groups.data?.items?.length > 0 && (
        <SideNavSection title="Lối tắt của bạn">
          {groups.data.items.map((g) => (
            <NavItem key={g.id} to={`/groups/${g.id}`} lead={<GroupAvatar group={g} size={36} />} label={g.name} />
          ))}
        </SideNavSection>
      )}
    </SideNav>
  );
}

/** Bố cục 2 cột: thanh điều hướng chung bên trái + nội dung. */
export function NavPage({ children }) {
  return <NavPageLayout nav={<MainNav />}>{children}</NavPageLayout>;
}
