import { lazy, Suspense, useEffect } from 'react';
import { Navigate, Route, Routes, useLocation, useNavigationType } from 'react-router-dom';
import AppHeader from './components/layout/AppHeader.jsx';
import AuthLayout from './components/layout/AuthLayout.jsx';
import NotFound from './pages/NotFound.jsx';
import SessionExpiredDialog from './components/SessionExpiredDialog.jsx';
import { LoginRequiredProvider } from './components/LoginRequiredDialog.jsx';
import { useAuth } from './context/AuthContext.jsx';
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

// Screens that bring their own frame instead of the app header.
const AUTH_PATHS = ['/login', '/register', '/verify', '/forgot-password', '/reset-password'];
// Screens whose columns reach the edges of the window (no page padding).
const FULL_BLEED = /^\/(posts\/new|posts\/\d+\/edit|search|assistant|messages(\/\d+)?|groups(\/\d+)?)$/;

function RequireAuth({ children, admin }) {
  const { user, ready } = useAuth();
  const loc = useLocation();
  if (!ready) return null;
  if (!user) return <Navigate to="/login" state={{ from: loc.pathname + loc.search }} replace />;
  if (admin && user.role !== 'ADMIN') return <Navigate to="/" replace />;
  return children;
}

export default function App() {
  const location = useLocation();
  const navType = useNavigationType();
  // Mở bài từ một danh sách → giữ trang nền (background) và hiện bài dạng lớp phủ.
  const background = location.state?.background;
  const path = (background || location).pathname;
  const ownFrame = AUTH_PATHS.includes(path) || path === '/admin' || path.startsWith('/admin/');

  // Sang trang mới thì lên đầu trang; Back / đóng lớp phủ (POP) thì danh sách tự khôi phục vị trí cuộn cũ.
  useEffect(() => {
    if (navType === 'PUSH' && !background) window.scrollTo(0, 0);
  }, [location.key]); // eslint-disable-line react-hooks/exhaustive-deps
  return (
    <LoginRequiredProvider>
      {!ownFrame && <AppHeader />}
      <SessionExpiredDialog />
      <main className={ownFrame || FULL_BLEED.test(path) ? undefined : 'fb-page'}>
        <Routes location={background || location}>
          <Route path="/" element={<Feed />} />
          <Route path="/search" element={<Search />} />
          <Route path="/assistant" element={<RequireAuth><AiAssistant /></RequireAuth>} />
          <Route element={<AuthLayout />}>
            <Route path="/login" element={<Login />} />
            <Route path="/register" element={<Register />} />
            <Route path="/verify" element={<VerifyEmail />} />
            <Route path="/forgot-password" element={<ForgotPassword />} />
            <Route path="/reset-password" element={<ResetPassword />} />
          </Route>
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
          <Route path="*" element={<NotFound />} />
        </Routes>
        {background && (
          <Routes>
            <Route path="/posts/:id" element={<PostModal />} />
          </Routes>
        )}
      </main>
    </LoginRequiredProvider>
  );
}
