import { lazy, Suspense, useEffect, useRef, useState } from 'react';
import { Link, Navigate, NavLink, Route, Routes, useLocation, useNavigate, useNavigationType } from 'react-router-dom';
import { Avatar } from './components/common.jsx';
import { useAuth } from './context/AuthContext.jsx';
import { useRealtime } from './context/RealtimeContext.jsx';
import { ForgotPassword, Login, Register, ResetPassword, VerifyEmail } from './pages/Auth.jsx';
import Feed from './pages/Feed.jsx';
import Search from './pages/Search.jsx';
import PostDetail, { PostModal } from './pages/PostDetail.jsx';
import PostForm from './pages/PostForm.jsx';
import Profile from './pages/Profile.jsx';
import Me, { Friends, MyPosts, MyReports, Saved } from './pages/Me.jsx';
import { NavPage } from './components/MainNav.jsx';
import Messages from './pages/Messages.jsx';
import { GroupDetail, Groups } from './pages/Groups.jsx';
import Notifications from './pages/Notifications.jsx';
import Admin from './pages/Admin.jsx';
import AiAssistant from './pages/AiAssistant.jsx';

// Component gallery for development only (/__ui); not part of the production bundle. Remove in WP17.
const UiKit = import.meta.env.DEV ? lazy(() => import('./pages/dev/UiKit.jsx')) : null;

function RequireAuth({ children, admin }) {
  const { user, ready } = useAuth();
  const loc = useLocation();
  if (!ready) return null;
  if (!user) return <Navigate to="/login" state={{ from: loc.pathname + loc.search }} replace />;
  if (admin && user.role !== 'ADMIN') return <Navigate to="/" replace />;
  return children;
}

function AccountMenu({ onClose }) {
  const { user, isAdmin, logout } = useAuth();
  const navigate = useNavigate();
  const ref = useRef(null);
  useEffect(() => {
    const h = (e) => { if (ref.current && !ref.current.contains(e.target)) onClose(); };
    setTimeout(() => document.addEventListener('click', h), 0);
    return () => document.removeEventListener('click', h);
  }, [onClose]);
  return (
    <div className="fb-menu" ref={ref} onClick={onClose}>
      <Link to={`/users/${user.id}`} className="item"><Avatar user={user} /><strong>{user.fullName}</strong></Link>
      <hr style={{ margin: '6px 0' }} />
      <Link to="/me" className="item"><span className="icon">⚙</span>Cài đặt tài khoản</Link>
      <Link to="/my-posts" className="item"><span className="icon">▤</span>Bài đăng của tôi</Link>
      <Link to="/saved" className="item"><span className="icon">🔖</span>Đã lưu</Link>
      {isAdmin && <Link to="/admin" className="item"><span className="icon">⚖</span>Trang quản trị</Link>}
      <button className="item" onClick={async () => { await logout(); navigate('/'); }}>
        <span className="icon">⎋</span>Đăng xuất
      </button>
    </div>
  );
}

function TopBar() {
  const { user } = useAuth();
  const { unreadMessages, unreadNotifications, connected } = useRealtime();
  const navigate = useNavigate();
  const [q, setQ] = useState('');
  const [menu, setMenu] = useState(false);
  const loc = useLocation();
  const at = (p) => loc.pathname.startsWith(p);

  return (
    <header className="fb-top">
      <div className="fb-top-inner">
        <div className="fb-left">
          <Link to="/" className="fb-logo" title="TechMarket">TM</Link>
          <form onSubmit={(e) => { e.preventDefault(); navigate(`/search?q=${encodeURIComponent(q)}`); }}>
            <input className="fb-search" placeholder="🔍 Tìm trên TechMarket" value={q} onChange={(e) => setQ(e.target.value)} />
          </form>
        </div>

        <nav className="fb-tabs">
          <NavLink to="/" end title="Trang chủ"><span className="ico">⌂</span><span className="label">Trang chủ</span></NavLink>
          <NavLink to="/groups" title="Nhóm"><span className="ico">👥</span><span className="label">Nhóm</span></NavLink>
          <NavLink to="/assistant" aria-label="Trợ lý mua sắm" title="Trợ lý mua sắm">
            <span className="ico" aria-hidden="true">✦</span><span className="label">Trợ lý mua sắm</span>
          </NavLink>
          {user && <NavLink to="/friends" title="Bạn bè"><span className="ico">☺</span><span className="label">Bạn bè</span></NavLink>}
        </nav>

        <div className="fb-right">
          {user ? (
            <>
              <Link to="/posts/new" className="fb-circle" title="Tạo bài đăng">＋</Link>
              <Link to="/messages" className={'fb-circle' + (at('/messages') ? ' active' : '')} title="Tin nhắn">
                ✉{unreadMessages > 0 && <span className="badge">{unreadMessages}</span>}
              </Link>
              <Link to="/notifications" className={'fb-circle' + (at('/notifications') ? ' active' : '')} title="Thông báo">
                🔔{unreadNotifications > 0 && <span className="badge">{unreadNotifications}</span>}
              </Link>
              <button className="fb-circle" onClick={() => setMenu((m) => !m)}
                title={connected ? 'Tài khoản · realtime đã kết nối' : 'Tài khoản · realtime chưa kết nối'}>
                <Avatar user={user} />
              </button>
              {menu && <AccountMenu onClose={() => setMenu(false)} />}
            </>
          ) : (
            <>
              <Link to="/login" className="btn secondary small">Đăng nhập</Link>
              <Link to="/register" className="btn small">Đăng ký</Link>
            </>
          )}
        </div>
      </div>
    </header>
  );
}

export default function App() {
  const location = useLocation();
  const navType = useNavigationType();
  // Mở bài từ một danh sách → giữ trang nền (background) và hiện bài dạng lớp phủ.
  const background = location.state?.background;

  // Sang trang mới thì lên đầu trang; Back / đóng lớp phủ (POP) thì danh sách tự khôi phục vị trí cuộn cũ.
  useEffect(() => {
    if (navType === 'PUSH' && !background) window.scrollTo(0, 0);
  }, [location.key]); // eslint-disable-line react-hooks/exhaustive-deps
  return (
    <>
      <TopBar />
      <main className="fb-page">
        <Routes location={background || location}>
          <Route path="/" element={<Feed />} />
          <Route path="/search" element={<Search />} />
          <Route path="/assistant" element={<RequireAuth><AiAssistant /></RequireAuth>} />
          <Route path="/login" element={<Login />} />
          <Route path="/register" element={<Register />} />
          <Route path="/verify" element={<VerifyEmail />} />
          <Route path="/forgot-password" element={<ForgotPassword />} />
          <Route path="/reset-password" element={<ResetPassword />} />
          <Route path="/posts/new" element={<RequireAuth><PostForm /></RequireAuth>} />
          <Route path="/posts/:id" element={<PostDetail />} />
          <Route path="/posts/:id/edit" element={<RequireAuth><PostForm /></RequireAuth>} />
          <Route path="/users/:id" element={<Profile />} />
          <Route path="/me" element={<RequireAuth><Me /></RequireAuth>} />
          <Route path="/friends" element={<RequireAuth><NavPage><Friends /></NavPage></RequireAuth>} />
          <Route path="/saved" element={<RequireAuth><NavPage><Saved /></NavPage></RequireAuth>} />
          <Route path="/my-posts" element={<RequireAuth><NavPage><MyPosts /></NavPage></RequireAuth>} />
          <Route path="/my-reports" element={<RequireAuth><NavPage><MyReports /></NavPage></RequireAuth>} />
          <Route path="/messages" element={<RequireAuth><Messages /></RequireAuth>} />
          <Route path="/messages/:id" element={<RequireAuth><Messages /></RequireAuth>} />
          <Route path="/groups" element={<Groups />} />
          <Route path="/groups/:id" element={<GroupDetail />} />
          <Route path="/notifications" element={<RequireAuth><Notifications /></RequireAuth>} />
          <Route path="/admin/*" element={<RequireAuth admin><Admin /></RequireAuth>} />
          {UiKit && <Route path="/__ui" element={<Suspense fallback={null}><UiKit /></Suspense>} />}
          <Route path="*" element={<div className="empty">Không tìm thấy trang</div>} />
        </Routes>
        {background && (
          <Routes>
            <Route path="/posts/:id" element={<PostModal />} />
          </Routes>
        )}
      </main>
    </>
  );
}
