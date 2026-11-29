import { useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { api } from '../api/client.js';
import { ErrorBox, LoadMore, Loading, Pager, ReportDialog, presenceText, useCursorList, useLoad } from '../components/common.jsx';
import { PostFeed } from '../components/FeedPost.jsx';
import { useRequireLogin } from '../components/LoginRequiredDialog.jsx';
import CommentItem from '../components/post/CommentItem.jsx';
import PostLink from '../components/post/PostLink.jsx';
import ProductCard from '../components/post/ProductCard.jsx';
import BlockConfirmDialog from '../components/profile/BlockConfirmDialog.jsx';
import EditProfileModal from '../components/profile/EditProfileModal.jsx';
import ProfileHeader from '../components/profile/ProfileHeader.jsx';
import RateModal from '../components/profile/RateModal.jsx';
import RatingStars from '../components/profile/RatingStars.jsx';
import RatingSummary from '../components/profile/RatingSummary.jsx';
import UserRow from '../components/social/UserRow.jsx';
import Button from '../components/ui/Button.jsx';
import Card from '../components/ui/Card.jsx';
import Chip from '../components/ui/Chip.jsx';
import EmptyState from '../components/ui/EmptyState.jsx';
import Icon from '../components/ui/Icon.jsx';
import IconButton from '../components/ui/IconButton.jsx';
import PopoverMenu from '../components/ui/PopoverMenu.jsx';
import { useAuth } from '../context/AuthContext.jsx';
import { usePresence } from '../context/RealtimeContext.jsx';
import { useToast } from '../context/ToastContext.jsx';
import { invalidateLists } from '../postStore.js';
import { CONDITIONS, money, timeShort } from '../utils.js';

/** USER-03 — trang cá nhân. Hồ sơ của mình dùng đúng bố cục này, chỉ khác hàng nút. */
export default function Profile() {
  const { id } = useParams();
  return <ProfilePage key={id} id={id} />;
}

function ProfilePage({ id }) {
  const { user } = useAuth();
  const isMe = !!user && String(user.id) === id;
  // My own page follows the edits made in the "Chỉnh sửa hồ sơ" dialog (here or from the account menu).
  const edited = isMe ? JSON.stringify([user.fullName, user.bio, user.location, user.avatarUrl, user.coverUrl]) : '';
  const profile = useLoad(() => api.get(`/users/${id}`), [id, user?.id, edited]);
  const [tab, setTab] = useState('posts');

  if (profile.error) {
    if (profile.error.status !== 404 && profile.error.status !== 403) return <ErrorBox error={profile.error} />;
    return (
      <div className="ui-profile-missing">
        <EmptyState
          icon="user" tone="warning" title="Trang này không khả dụng"
          text="Liên kết có thể đã hỏng hoặc trang đã bị gỡ."
          actions={<Button as={Link} to="/" variant="secondary" icon="home">Về Bảng tin</Button>}
        />
      </div>
    );
  }
  const p = profile.data;
  if (!p) return <Loading />;

  const tabs = [
    { id: 'posts', label: 'Bài đăng' },
    { id: 'ratings', label: 'Đánh giá', count: p.ratingCount },
    { id: 'about', label: 'Giới thiệu' },
    // TODO(design): the two follower lists are not in the design; kept as extra tabs (Q5).
    { id: 'followers', label: 'Người theo dõi', count: p.followerCount },
    { id: 'following', label: 'Đang theo dõi', count: p.followingCount },
  ];

  return (
    <>
      <ProfileHeader
        profile={p} tabs={tabs} tab={tab} onTabChange={setTab}
        actions={isMe ? <OwnerActions /> : <VisitorActions profile={p} onChanged={profile.reload} />}
      />
      <div className="ui-profile-body">
        <aside className="ui-profile-body__side">
          <Intro profile={p} />
          <RatingPanel profile={p} />
        </aside>
        <section className="ui-profile-body__main">
          {tab === 'posts' && <UserPosts userId={p.id} />}
          {tab === 'ratings' && <Ratings userId={p.id} />}
          {tab === 'about' && <Intro profile={p} />}
          {tab === 'followers' && <UserList key="followers" url={`/users/${p.id}/followers`} />}
          {tab === 'following' && <UserList key="following" url={`/users/${p.id}/following`} />}
        </section>
      </div>
    </>
  );
}

function OwnerActions() {
  const [editing, setEditing] = useState(false);
  return (
    <>
      <Button variant="secondary" icon="pencil" onClick={() => setEditing(true)}>Chỉnh sửa hồ sơ</Button>
      <Button as={Link} to="/posts/new" icon="plus">Đăng bán</Button>
      {editing && <EditProfileModal onClose={() => setEditing(false)} />}
    </>
  );
}

function VisitorActions({ profile, onChanged }) {
  const { user, isAdmin } = useAuth();
  const toast = useToast();
  const navigate = useNavigate();
  const requireLogin = useRequireLogin();
  const [dialog, setDialog] = useState(null); // 'rate' | 'report' | 'block'
  const [busy, setBusy] = useState(false);
  const rel = profile.relationship;
  const following = !!rel?.isFollowing;
  const close = () => setDialog(null);

  const act = async (fn, message) => {
    setBusy(true);
    try {
      await fn();
      invalidateLists();
      if (message) toast.push(message);
      onChanged();
    } catch (e) {
      toast.error(e);
    } finally {
      setBusy(false);
    }
  };

  const toggleFollow = () => {
    if (!user) return requireLogin();
    return following
      ? act(() => api.del(`/users/${profile.id}/follow`), 'Đã bỏ theo dõi')
      : act(() => api.post(`/users/${profile.id}/follow`), 'Đã theo dõi');
  };

  const message = async () => {
    if (!user) return requireLogin('message');
    try {
      const c = await api.post('/conversations', { userId: profile.id });
      navigate(`/messages/${c.id}`);
    } catch (e) {
      toast.error(e);
    }
  };

  const block = async () => {
    setBusy(true);
    try {
      await api.post(`/users/${profile.id}/block`);
      invalidateLists();
      toast.push('Đã chặn');
      navigate('/');
    } catch (e) {
      toast.error(e);
      setBusy(false);
      close();
    }
  };

  // TODO(backend): there is no share-profile API; the link is copied.
  const copyLink = async () => {
    const link = `${window.location.origin}/users/${profile.id}`;
    try {
      await navigator.clipboard.writeText(link);
      toast.push('Đã sao chép liên kết trang cá nhân');
    } catch {
      toast.push(link);
    }
  };

  return (
    <>
      <Button
        variant={following ? 'secondary' : 'primary'} icon={following ? 'user-check' : 'user-plus'}
        disabled={busy} onClick={toggleFollow}
      >
        {following ? 'Đang theo dõi' : 'Theo dõi'}
      </Button>
      <Button icon="message-square" onClick={message}>Nhắn tin</Button>
      {rel && (
        <Button
          variant="soft" icon="star" disabled={!rel.canRate} onClick={() => setDialog('rate')}
          title={rel.canRate ? undefined : 'Chỉ đánh giá được người đã nhắn tin qua lại với bạn'}
        >
          Đánh giá
        </Button>
      )}
      <PopoverMenu
        label="Tuỳ chọn trang cá nhân"
        trigger={(props) => <IconButton icon="more-horizontal" label="Tuỳ chọn trang cá nhân" size="sm" {...props} />}
        items={[
          { id: 'share', label: 'Chia sẻ trang cá nhân', icon: 'share', onSelect: copyLink },
          user && !isAdmin && { id: 'report', label: 'Báo cáo người dùng', icon: 'flag', onSelect: () => setDialog('report') },
          user && { id: 'block', label: 'Chặn', icon: 'ban', danger: true, onSelect: () => setDialog('block') },
        ]}
      />
      {dialog === 'rate' && <RateModal person={profile} onClose={() => { close(); onChanged(); }} />}
      {dialog === 'report' && (
        <ReportDialog
          targetType="USER" targetId={profile.id} onClose={close}
          preview={{ image: profile.avatarUrl, title: profile.fullName, sub: profile.location }}
        />
      )}
      {dialog === 'block' && <BlockConfirmDialog name={profile.fullName} busy={busy} onConfirm={block} onCancel={close} />}
    </>
  );
}

function Intro({ profile }) {
  const presence = usePresence(profile.id);
  const activity = presenceText(presence);
  return (
    <Card variant="panel">
      <h2 className="ui-panel-title">Giới thiệu</h2>
      {profile.bio
        ? <p className="ui-profile-intro__bio">{profile.bio}</p>
        : <p className="ui-note">Chưa có giới thiệu</p>}
      {profile.location && (
        <div className="ui-profile-intro__line"><Icon name="map-pin" size="sm" />{profile.location}</div>
      )}
      {/* TODO(backend): response time and verified email are not part of PublicProfile, so they are hidden. */}
      {activity && <div className="ui-profile-intro__line"><Icon name="clock" size="sm" />{activity}</div>}
    </Card>
  );
}

function RatingPanel({ profile }) {
  const res = useLoad(
    () => api.get(`/users/${profile.id}/ratings`, { page: 0, size: 1 }),
    [profile.id, profile.ratingCount, profile.ratingAvg],
  );
  if (!res.data) return <ErrorBox error={res.error} />;
  return (
    <Card variant="panel">
      <h2 className="ui-panel-title">Đánh giá</h2>
      <RatingSummary summary={res.data.summary} />
    </Card>
  );
}

const FILTERS = [
  { status: '', chip: 'Tất cả', title: 'Dòng thời gian' },
  { status: 'AVAILABLE', chip: 'Đang bán', title: 'Bài đang bán' },
  { status: 'SOLD', chip: 'Đã bán', title: 'Bài đã bán' },
];

/**
 * Tab "Bài đăng". TODO(design): "Tất cả" keeps the timeline (posts + shares) of the previous page,
 * the two status filters show the product grid of the design.
 */
function UserPosts({ userId }) {
  const [status, setStatus] = useState('');
  return (
    <>
      <div className="ui-profile-posts__head">
        <h2 className="ui-profile-posts__title">{FILTERS.find((f) => f.status === status).title}</h2>
        <div className="ui-profile-posts__chips">
          {FILTERS.map((f) => (
            <Chip key={f.chip} selected={status === f.status} onClick={() => setStatus(f.status)}>{f.chip}</Chip>
          ))}
        </div>
      </div>
      {status ? <PostsByStatus key={status} userId={userId} status={status} /> : <Timeline userId={userId} />}
    </>
  );
}

function Timeline({ userId }) {
  const { user } = useAuth();
  const list = useCursorList((cursor) => api.get(`/users/${userId}/timeline`, { cursor, size: 10 }), [userId, user?.id],
    `timeline:${userId}:${user?.id ?? 'guest'}`);
  return (
    <div className="ui-profile-posts__timeline">
      <ErrorBox error={list.error} />
      <PostFeed items={list.items} empty={list.loading ? 'Đang tải…' : 'Chưa có bài viết nào'} />
      <LoadMore list={list} />
    </div>
  );
}

function PostsByStatus({ userId, status }) {
  const [page, setPage] = useState(0);
  const res = useLoad(() => api.get(`/users/${userId}/posts`, { status, page, size: 9 }), [userId, status, page]);
  return (
    <>
      <ErrorBox error={res.error} />
      {res.data?.items.length === 0 && <p className="ui-list-note">Chưa có bài đăng nào</p>}
      <div className="ui-profile-posts__grid">
        {res.data?.items.map((post) => (
          <ProductCard
            key={post.id} as={PostLink} id={post.id} image={post.thumbnailUrl || post.images?.[0]?.url}
            badge={post.status === 'SOLD' ? 'Đã bán' : CONDITIONS[post.condition]}
            price={money(post.price)} title={post.title}
            meta={[post.location, timeShort(post.createdAt)].filter(Boolean).join(' · ')}
          />
        ))}
      </div>
      <Pager page={res.data} onChange={setPage} />
    </>
  );
}

function Ratings({ userId }) {
  const [page, setPage] = useState(0);
  const res = useLoad(() => api.get(`/users/${userId}/ratings`, { page, size: 10 }), [userId, page]);
  if (!res.data) return <ErrorBox error={res.error} />;
  const { summary, items } = res.data;
  return (
    <Card variant="panel">
      <h2 className="ui-panel-title">Đánh giá ({summary.count})</h2>
      {items.items.length === 0 && <p className="ui-note">Chưa có đánh giá</p>}
      {items.items.map((r) => (
        <CommentItem
          key={r.id} user={r.rater} time={timeShort(r.updatedAt)}
          content={<><RatingStars value={r.stars} />{r.comment && <div>{r.comment}</div>}</>}
        />
      ))}
      <Pager page={items} onChange={setPage} />
    </Card>
  );
}

function UserList({ url }) {
  const [page, setPage] = useState(0);
  const res = useLoad(() => api.get(url, { page, size: 20 }), [url, page]);
  return (
    <Card variant="panel">
      <ErrorBox error={res.error} />
      {res.data?.items.length === 0 && <p className="ui-note">Chưa có ai</p>}
      {res.data?.items.map((u) => (
        <UserRow key={u.id} user={u} sub={u.ratingAvg > 0 ? `★ ${Number(u.ratingAvg).toFixed(1)}` : undefined} />
      ))}
      <Pager page={res.data} onChange={setPage} />
    </Card>
  );
}
