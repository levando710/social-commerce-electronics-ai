import { useEffect, useState } from 'react';
import { Link, useParams, useSearchParams } from 'react-router-dom';
import { api } from '../api/client.js';
import { ErrorBox, LoadMore, Loading, Pager, ReportDialog, useCursorList, useLoad } from '../components/common.jsx';
import { PostFeed } from '../components/FeedPost.jsx';
import CreateGroupModal from '../components/group/CreateGroupModal.jsx';
import GroupHeader from '../components/group/GroupHeader.jsx';
import GroupSettingsPanels from '../components/group/GroupSettingsPanels.jsx';
import MemberRow from '../components/group/MemberRow.jsx';
import { PRIVACY, ROLE, compactCount } from '../components/group/groupText.js';
import { SidebarLayout } from '../components/layout/PageLayouts.jsx';
import { NavItem } from '../components/layout/SideNav.jsx';
import { useRequireLogin } from '../components/LoginRequiredDialog.jsx';
import Composer from '../components/post/Composer.jsx';
import GroupCard from '../components/social/GroupCard.jsx';
import Alert from '../components/ui/Alert.jsx';
import Avatar from '../components/ui/Avatar.jsx';
import Button from '../components/ui/Button.jsx';
import Card from '../components/ui/Card.jsx';
import Chip from '../components/ui/Chip.jsx';
import ConfirmDialog from '../components/ui/ConfirmDialog.jsx';
import GroupAvatar from '../components/ui/GroupAvatar.jsx';
import Icon from '../components/ui/Icon.jsx';
import IconButton from '../components/ui/IconButton.jsx';
import Modal from '../components/ui/Modal.jsx';
import PopoverMenu from '../components/ui/PopoverMenu.jsx';
import SearchInput from '../components/ui/SearchInput.jsx';
import StatusBadge from '../components/ui/StatusBadge.jsx';
import TextArea from '../components/ui/TextArea.jsx';
import { useAuth } from '../context/AuthContext.jsx';
import { useToast } from '../context/ToastContext.jsx';
import { invalidateLists } from '../postStore.js';
import { timeAgo } from '../utils.js';
import './Groups.css';

const SHORTCUTS = 5;

/** What the sidebar says under a joined group. TODO(backend): no "last activity" of a group. */
const myRoleLine = (role) => ({ OWNER: 'Bạn là chủ nhóm', ADMIN: 'Bạn là quản trị viên' }[role] || 'Thành viên');

/**
 * Trang Nhóm: cột trái có tìm kiếm, điều hướng và danh sách nhóm đã tham gia;
 * bên phải là bài viết từ các nhóm đã tham gia, hoặc lưới nhóm khi khám phá / tìm kiếm.
 */
export function Groups() {
  const { user } = useAuth();
  const [sp, setSp] = useSearchParams();
  const q = sp.get('q') || '';
  const view = q ? 'discover' : sp.get('view') || (user ? 'feed' : 'discover');
  const [search, setSearch] = useState(q);
  const [create, setCreate] = useState(false);
  const [showAll, setShowAll] = useState(false);
  const joined = useLoad(() => (user ? api.get('/groups', { joined: true, size: 50 }) : Promise.resolve(null)), [user?.id]);
  const mine = joined.data?.items || [];

  const go = (params) => { setSearch(''); setSp(params); };

  const sidebar = (
    <div className="ui-groups-side">
      <h1>Nhóm</h1>
      <form role="search" onSubmit={(e) => { e.preventDefault(); setSp(search.trim() ? { q: search.trim() } : { view: 'discover' }); }}>
        <SearchInput placeholder="Tìm kiếm nhóm" value={search} onChange={(e) => setSearch(e.target.value)} />
      </form>
      {user && <NavItem icon="home" label="Bảng tin của bạn" active={view === 'feed'} onClick={() => go({ view: 'feed' })} />}
      <NavItem icon="layout-grid" label="Khám phá" active={view === 'discover'} onClick={() => go({ view: 'discover' })} />
      {user && (
        <>
          <Button variant="soft" size="sm" icon="plus" block onClick={() => setCreate(true)}>Tạo nhóm mới</Button>
          <div className="ui-groups-side__joined">
            <div className="ui-groups-side__head">
              <h2>Nhóm bạn đã tham gia</h2>
              {mine.length > SHORTCUTS && (
                <Button variant="ghost" size="sm" onClick={() => setShowAll(!showAll)}>{showAll ? 'Thu gọn' : 'Xem tất cả'}</Button>
              )}
            </div>
            {joined.data && mine.length === 0 && <p className="ui-note">Bạn chưa tham gia nhóm nào.</p>}
            {(showAll ? mine : mine.slice(0, SHORTCUTS)).map((g) => (
              <Link key={g.id} to={`/groups/${g.id}`} className="ui-groups-side__item">
                <GroupAvatar group={g} size={44} />
                <span>
                  <span className="ui-groups-side__name">{g.name}</span>
                  <span className="ui-groups-side__sub">{myRoleLine(g.myRole)}</span>
                </span>
              </Link>
            ))}
          </div>
        </>
      )}
    </div>
  );

  return (
    <SidebarLayout sidebar={sidebar}>
      {view === 'feed' ? <JoinedGroupsFeed hasGroups={mine.length > 0} /> : <DiscoverGroups key={q} q={q} />}
      {create && <CreateGroupModal onClose={() => setCreate(false)} />}
    </SidebarLayout>
  );
}

/** Bài viết mới từ mọi nhóm đã tham gia — lướt vô hạn, ghi nhớ vị trí khi quay lại. */
function JoinedGroupsFeed({ hasGroups }) {
  const { user } = useAuth();
  const list = useCursorList((cursor) => api.get('/groups/feed', { cursor, size: 10 }), [user?.id], `groupsfeed:${user?.id}`);
  return (
    <div className="ui-groups-feed">
      <h2 className="ui-groups-title">Bảng tin của bạn</h2>
      <p className="ui-groups-sub">Bài viết mới từ các nhóm bạn đã tham gia</p>
      <ErrorBox error={list.error} />
      <PostFeed items={list.items} empty={list.waiting ? 'Đang tải…'
        : hasGroups ? 'Các nhóm của bạn chưa có bài viết nào' : 'Tham gia nhóm để xem bài viết tại đây — chọn "Khám phá" bên trái.'} />
      <LoadMore list={list} />
    </div>
  );
}

function DiscoverGroups({ q }) {
  const { user } = useAuth();
  const [page, setPage] = useState(0);
  const res = useLoad(() => api.get('/groups', { q, page, size: 18 }), [q, page, user?.id]);
  return (
    <>
      <h2 className="ui-groups-title">{q ? `Kết quả cho "${q}"` : 'Khám phá nhóm'}</h2>
      <p className="ui-groups-sub">{q ? res.data && `${res.data.totalItems} nhóm` : 'Gợi ý cho bạn'}</p>
      <ErrorBox error={res.error} />
      {res.data?.items.length === 0 && <Card className="ui-feed-empty"><p className="ui-list-note">Không có nhóm nào</p></Card>}
      <div className="ui-groups-grid">
        {res.data?.items.map((g) => (
          <GroupCard
            key={g.id} group={g}
            sub={`${PRIVACY[g.privacy]} · ${compactCount(g.memberCount)} thành viên`}
            action={<JoinButton group={g} />}
          />
        ))}
      </div>
      <Pager page={res.data} onChange={setPage} />
    </>
  );
}

/** The button of a discovery card. A pending request is only known once it was sent or refused here. */
function JoinButton({ group }) {
  const { user } = useAuth();
  const toast = useToast();
  const requireLogin = useRequireLogin();
  const [state, setState] = useState(group.myRole ? 'joined' : 'none');
  const [busy, setBusy] = useState(false);

  const run = async (fn) => {
    setBusy(true);
    try { await fn(); } catch (e) {
      if (e.code === 'REQUEST_ALREADY_PENDING') setState('pending');
      else if (e.code === 'ALREADY_MEMBER') setState('joined');
      else toast.error(e);
    } finally { setBusy(false); }
  };

  if (state === 'joined') {
    return <Button as={Link} to={`/groups/${group.id}`} variant="secondary" size="sm" block>Đã tham gia</Button>;
  }
  if (state === 'pending') {
    return (
      <Button variant="secondary" size="sm" block disabled={busy}
        onClick={() => run(async () => { await api.del(`/groups/${group.id}/join-requests/me`); setState('none'); toast.push('Đã hủy yêu cầu'); })}>
        Đã gửi yêu cầu · Hủy
      </Button>
    );
  }
  return (
    <Button variant="soft" size="sm" block disabled={busy}
      onClick={() => (!user ? requireLogin() : run(async () => {
        const r = await api.post(`/groups/${group.id}/join`, {});
        if (r.status === 'JOINED') invalidateLists();
        setState(r.status === 'JOINED' ? 'joined' : 'pending');
        toast.push(r.status === 'JOINED' ? 'Đã tham gia nhóm' : 'Đã gửi yêu cầu, chờ duyệt');
      }))}>
      Tham gia nhóm
    </Button>
  );
}

/** GRP-17 + các thao tác trong nhóm. */
export function GroupDetail() {
  const { id } = useParams();
  return <GroupPage key={id} id={id} />;
}

function GroupPage({ id }) {
  const { user, isAdmin } = useAuth();
  const toast = useToast();
  const requireLogin = useRequireLogin();
  const [tab, setTab] = useState('discussion');
  const [dialog, setDialog] = useState(null); // 'leave' | 'owner' | 'report' | 'post'
  const [banned, setBanned] = useState(false);
  const [busy, setBusy] = useState(false);
  const g = useLoad(() => api.get(`/groups/${id}`), [id, user?.id]);
  const group = g.data;
  const manager = group?.myRole === 'OWNER' || group?.myRole === 'ADMIN';
  const canSee = !!group && (group.privacy === 'PUBLIC' || !!group.myRole || isAdmin);
  const faces = useLoad(() => (canSee ? api.get(`/groups/${id}/members`, { size: 5 }) : Promise.resolve(null)), [id, canSee, group?.memberCount]);
  const pending = useLoad(
    () => (manager ? api.get(`/groups/${id}/join-requests`, { status: 'PENDING', size: 1 }) : Promise.resolve(null)),
    [id, manager],
  );

  if (g.loading && !group) return <Loading />;
  if (!group) return <div className="ui-group-body"><div className="ui-group-column"><ErrorBox error={g.error} /></div></div>;

  // Reloading keeps the page on screen: useLoad drops the data only when the request fails.
  const refresh = () => { g.reload(); pending.reload(); };

  const act = async (fn, msg) => {
    setBusy(true);
    try {
      const r = await fn();
      if (msg) toast.push(typeof msg === 'function' ? msg(r) : msg);
      refresh();
    } catch (e) {
      if (e.code === 'BANNED_FROM_GROUP') setBanned(true);
      else toast.error(e);
    } finally {
      setBusy(false);
    }
  };

  const join = () => {
    if (!user) return requireLogin();
    setDialog(null);
    return act(async () => {
      const result = await api.post(`/groups/${id}/join`, {});
      if (result.status === 'JOINED') invalidateLists();
      return result;
    },
      (r) => (r.status === 'JOINED' ? 'Đã tham gia nhóm' : 'Đã gửi yêu cầu, chờ duyệt'));
  };

  const askLeave = () => setDialog(group.myRole === 'OWNER' ? 'owner' : 'leave');
  const leave = async () => {
    await act(() => api.del(`/groups/${id}/members/me`), 'Đã rời nhóm');
    invalidateLists();
    setTab('discussion');
    setDialog(null);
  };

  const pendingRequest = group.myRequestStatus === 'PENDING';
  const canReport = user && !isAdmin && group.myRole !== 'OWNER';
  const locked = group.status === 'LOCKED';

  const joinControl = (props) => (pendingRequest
    ? (
      <Button variant="secondary" disabled={busy} {...props}
        onClick={() => act(() => api.del(`/groups/${id}/join-requests/me`), 'Đã hủy yêu cầu')}>
        Đã gửi yêu cầu · Hủy
      </Button>
    )
    : (
      <Button icon="user-plus" disabled={busy || banned} onClick={join} {...props}>
        {group.privacy === 'PRIVATE' ? 'Gửi yêu cầu tham gia' : 'Tham gia nhóm'}
      </Button>
    ));

  const reportMenu = canReport && (
    // TODO(design): the group header of the design has no report entry; it sits in a "…" menu.
    <PopoverMenu
      label="Tuỳ chọn nhóm"
      items={[{ id: 'report', label: 'Báo cáo nhóm', icon: 'flag', onSelect: () => setDialog('report') }]}
      trigger={(props) => <IconButton icon="more-horizontal" label="Tuỳ chọn nhóm" size="sm" {...props} />}
    />
  );

  const bannedAlert = banned && (
    <Alert tone="danger" icon="ban" title="Bạn không thể tham gia nhóm này">Bạn đã bị quản trị viên cấm khỏi nhóm.</Alert>
  );

  const report = dialog === 'report' && (
    <ReportDialog targetType="GROUP" targetId={group.id} onClose={() => setDialog(null)}
      preview={{ image: group.coverUrl, title: group.name, sub: `Nhóm ${PRIVACY[group.privacy]}` }} />
  );

  if (!canSee) {
    return (
      <Card variant="raised" className="ui-group-closed">
        <div className="ui-group-closed__head">
          <GroupAvatar group={group} size={56} />
          <div>
            <h1>{group.name}</h1>
            <p><Icon name="lock" size="sm" />Nhóm Riêng tư · {compactCount(group.memberCount)} thành viên</p>
          </div>
          {reportMenu}
        </div>
        {group.description && <p className="ui-group-closed__text">{group.description}</p>}
        {locked && <Alert tone="warning" title="Nhóm đang bị khóa" />}
        {bannedAlert || (
          <Alert tone="info" icon="lock" title="Nhóm này là riêng tư">Tham gia để xem bài đăng và thành viên.</Alert>
        )}
        {joinControl({ block: true })}
        {report}
      </Card>
    );
  }

  const tabs = [{ id: 'discussion', label: 'Thảo luận' }, { id: 'members', label: 'Thành viên' }];
  if (manager) {
    tabs.push(
      { id: 'requests', label: 'Yêu cầu tham gia', count: pending.data?.totalItems || undefined },
      { id: 'settings', label: 'Cài đặt' },
    );
  }
  const current = tabs.some((t) => t.id === tab) ? tab : 'discussion';
  const onDiscussion = current === 'discussion';

  const actions = (
    <>
      {manager && !onDiscussion && <StatusBadge tone="ai">Bạn là {ROLE[group.myRole]}</StatusBadge>}
      {!group.myRole && joinControl()}
      {group.myRole && (onDiscussion || !manager) && (
        <PopoverMenu
          label="Thành viên nhóm"
          items={[{ id: 'leave', label: 'Rời nhóm', icon: 'log-out', onSelect: askLeave }]}
          trigger={(props) => <Button variant="secondary" icon="chevron-down" {...props}>Đã tham gia</Button>}
        />
      )}
      {onDiscussion && !locked && (
        group.myRole
          ? <Button as={Link} to={`/posts/new?groupId=${group.id}`} icon="plus">Đăng bài trong nhóm</Button>
          : <Button variant="secondary" icon="plus" onClick={() => (user ? setDialog('post') : requireLogin())}>Đăng bài trong nhóm</Button>
      )}
      {reportMenu}
    </>
  );

  return (
    <>
      <GroupHeader
        group={group} faces={onDiscussion ? faces.data?.items : null} actions={actions} tall={onDiscussion}
        tabs={tabs} tab={current} onTab={setTab}
      />
      <div className="ui-group-body">
        {locked && <Alert tone="warning" title="Nhóm đang bị khóa" className="ui-group-alert" />}
        {bannedAlert && <div className="ui-group-alert">{bannedAlert}</div>}
        {onDiscussion && (
          <div className="ui-group-discussion">
            <div>
              {group.myRole && !locked && <Composer groupId={group.id} compact />}
              <GroupPosts group={group} manager={manager} />
            </div>
            <About group={group} onLeave={group.myRole ? askLeave : null} />
          </div>
        )}
        {current !== 'discussion' && (
          <div className="ui-group-column">
            {current === 'members' && <Members group={group} onChanged={refresh} />}
            {current === 'requests' && <Requests groupId={group.id} onChanged={refresh} />}
            {current === 'settings' && <GroupSettingsPanels group={group} onChanged={refresh} />}
          </div>
        )}
      </div>

      {dialog === 'leave' && (
        <ConfirmDialog
          tone="danger" icon="log-out" title="Rời nhóm?" confirmLabel="Rời nhóm" busy={busy}
          onConfirm={leave} onCancel={() => setDialog(null)}
        />
      )}
      {dialog === 'owner' && (
        <ConfirmDialog
          tone="warning" title="Bạn đang là chủ nhóm"
          text="Hãy chuyển quyền sở hữu cho một quản trị viên trước khi rời nhóm."
          cancelLabel="Để sau" confirmLabel="Chuyển quyền"
          onConfirm={() => { setTab('settings'); setDialog(null); }} onCancel={() => setDialog(null)}
        />
      )}
      {dialog === 'post' && (
        <Modal title="Đăng bài trong nhóm" onClose={() => setDialog(null)}>
          <Alert tone="info" icon="users" title="Tham gia nhóm để đăng bài">Chỉ thành viên mới đăng được bài trong nhóm.</Alert>
          <div className="ui-modal__footer">{joinControl({ block: true })}</div>
        </Modal>
      )}
      {report}
    </>
  );
}

function About({ group, onLeave }) {
  const isPrivate = group.privacy === 'PRIVATE';
  return (
    <Card variant="raised" as="aside" className="ui-group-about">
      <h2>Giới thiệu</h2>
      <p className="ui-group-about__text">{group.description || 'Chưa có mô tả'}</p>
      <div className="ui-group-about__fact">
        <Icon name={isPrivate ? 'lock' : 'globe'} size="md" />
        <div>
          <strong>{PRIVACY[group.privacy]}</strong>
          <span>{isPrivate ? 'Chỉ thành viên xem được bài đăng' : 'Ai cũng xem được thành viên và bài đăng'}</span>
        </div>
      </div>
      <div className="ui-group-about__fact">
        <Icon name={group.autoApprove ? 'check' : 'clock'} size="md" />
        <div>
          <strong>{group.autoApprove ? 'Tự động duyệt' : 'Duyệt thủ công'}</strong>
          <span>{group.autoApprove ? 'Yêu cầu tham gia được chấp nhận ngay' : 'Quản trị viên duyệt thành viên mới'}</span>
        </div>
      </div>
      {/* TODO(design): the owner and the creation date are not in the design; kept from the previous page. */}
      <p className="ui-group-about__owner">
        Chủ nhóm: <Link to={`/users/${group.owner.id}`}>{group.owner.fullName}</Link> · Tạo {timeAgo(group.createdAt)}
      </p>
      {onLeave && <Button variant="secondary" icon="log-out" block onClick={onLeave}>Rời nhóm</Button>}
    </Card>
  );
}

function GroupPosts({ group, manager }) {
  const toast = useToast();
  const list = useCursorList((cursor) => api.get(`/groups/${group.id}/posts`, { cursor, size: 10 }), [group.id], `group:${group.id}`);
  const [removing, setRemoving] = useState(null);
  const [busy, setBusy] = useState(false);

  const remove = async () => {
    setBusy(true);
    try {
      await api.del(`/groups/${group.id}/posts/${removing.id}`);
      invalidateLists();
      list.setItems((old) => old.filter((p) => p.id !== removing.id));
      toast.push('Đã gỡ bài khỏi nhóm');
    } catch (e) {
      toast.error(e);
    } finally {
      setBusy(false);
      setRemoving(null);
    }
  };

  return (
    <>
      <ErrorBox error={list.error} />
      <PostFeed
        items={list.items} empty={list.waiting ? 'Đang tải…' : 'Nhóm chưa có bài viết'}
        extraMenu={manager ? (post) => [{ id: 'ungroup', label: 'Gỡ khỏi nhóm', icon: 'x', danger: true, onSelect: () => setRemoving(post) }] : undefined}
      />
      <LoadMore list={list} />
      {removing && (
        <ConfirmDialog
          title="Gỡ bài khỏi nhóm?" text={`“${removing.title}” sẽ không còn hiển thị trong nhóm.`}
          confirmLabel="Gỡ khỏi nhóm" busy={busy} onConfirm={remove} onCancel={() => setRemoving(null)}
        />
      )}
    </>
  );
}

function Members({ group, onChanged }) {
  const toast = useToast();
  const { user } = useAuth();
  const [q, setQ] = useState('');
  const [page, setPage] = useState(0);
  const [ask, setAsk] = useState(null); // { kind: 'remove' | 'ban' | 'transfer', member }
  const [reason, setReason] = useState('');
  const [busy, setBusy] = useState(false);
  const res = useLoad(() => api.get(`/groups/${group.id}/members`, { q, page, size: 30 }), [group.id, q, page]);
  const viewer = group.myRole === 'OWNER' || group.myRole === 'ADMIN' ? group.myRole : null;
  const items = res.data?.items;

  const close = () => { setAsk(null); setReason(''); };
  const act = async (fn, msg) => {
    setBusy(true);
    try {
      await fn();
      toast.push(msg);
      res.reload();
      onChanged();
    } catch (e) {
      toast.error(e);
    } finally {
      setBusy(false);
      close();
    }
  };
  const role = (m, to, msg) => act(() => api.patch(`/groups/${group.id}/members/${m.user.id}/role`, { role: to }), msg);
  const target = ask?.member.user;

  return (
    <Card variant="raised" className="ui-group-list">
      <div className="ui-group-list__head">
        <h2>Thành viên · {group.memberCount.toLocaleString('vi-VN')}</h2>
        <SearchInput placeholder="Tìm thành viên…" value={q} onChange={(e) => { setQ(e.target.value); setPage(0); }} />
      </div>
      <ErrorBox error={res.error} />
      {viewer === 'ADMIN' && (
        <Alert tone="warning" icon="shield" title="Chỉ chủ nhóm mới gỡ được quản trị viên">Không ai có thể xóa hoặc cấm chủ nhóm.</Alert>
      )}
      {items?.length === 0 && <p className="ui-list-note">Không tìm thấy thành viên</p>}
      <ul>
        {items?.map((m) => (
          <MemberRow
            key={m.user.id} member={m} viewer={viewer} isSelf={m.user.id === user?.id}
            onPromote={() => role(m, 'ADMIN', 'Đã nâng làm quản trị viên')}
            onDemote={() => role(m, 'MEMBER', 'Đã gỡ quản trị viên')}
            onTransfer={() => setAsk({ kind: 'transfer', member: m })}
            onRemove={() => setAsk({ kind: 'remove', member: m })}
            onBan={() => setAsk({ kind: 'ban', member: m })}
          />
        ))}
      </ul>
      <Pager page={res.data} onChange={setPage} />

      {ask?.kind === 'remove' && (
        <ConfirmDialog
          icon="user-x" title="Xóa khỏi nhóm?" text={`${target.fullName} sẽ không còn là thành viên.`}
          confirmLabel="Xóa" busy={busy} onCancel={close}
          onConfirm={() => act(() => api.del(`/groups/${group.id}/members/${target.id}`), 'Đã xóa thành viên')}
        />
      )}
      {ask?.kind === 'ban' && (
        <ConfirmDialog
          icon="ban" title={`Cấm ${target.fullName}?`} text="Người bị cấm không thể gửi yêu cầu tham gia."
          confirmLabel="Cấm" busy={busy} onCancel={close}
          onConfirm={() => act(() => api.post(`/groups/${group.id}/bans`, { userId: target.id, reason: reason.trim() || null }), 'Đã cấm khỏi nhóm')}
        >
          <TextArea label="Lý do cấm (tùy chọn)" maxLength={300} value={reason} onChange={(e) => setReason(e.target.value)} />
        </ConfirmDialog>
      )}
      {ask?.kind === 'transfer' && (
        <ConfirmDialog
          tone="warning" title="Chuyển quyền chủ nhóm?"
          text={`${target.fullName} sẽ là chủ nhóm, bạn trở thành quản trị viên.`}
          confirmLabel="Chuyển quyền" busy={busy} onCancel={close}
          onConfirm={() => act(() => api.post(`/groups/${group.id}/transfer-ownership`, { newOwnerId: target.id }), 'Đã chuyển quyền sở hữu')}
        />
      )}
    </Card>
  );
}

// TODO(design): the design lists pending requests only; the history filter of the previous page stays as chips.
const REQUEST_STATUS = { PENDING: 'Chờ duyệt', APPROVED: 'Đã duyệt', REJECTED: 'Đã từ chối', CANCELLED: 'Đã hủy' };

function Requests({ groupId, onChanged }) {
  const toast = useToast();
  const [status, setStatus] = useState('PENDING');
  const [busy, setBusy] = useState(false);
  const res = useLoad(() => api.get(`/groups/${groupId}/join-requests`, { status, size: 50 }), [groupId, status]);
  const [items, setItems] = useState(null);
  useEffect(() => { setItems(res.data?.items ?? null); }, [res.data]);
  const post = (rid, action) => api.post(`/groups/${groupId}/join-requests/${rid}/${action}`);

  const run = async (fn) => {
    setBusy(true);
    try {
      await fn();
    } catch (e) {
      toast.error(e);
    } finally {
      setBusy(false);
      res.reload();
      onChanged();
    }
  };
  const review = (rid, action) => run(async () => {
    await post(rid, action);
    toast.push(action === 'approve' ? 'Đã duyệt' : 'Đã từ chối');
  });
  // One after the other: the first refusal stops the run.
  const approveAll = () => run(async () => {
    for (const r of items) await post(r.id, 'approve');
    toast.push(`Đã duyệt ${items.length} yêu cầu`);
  });

  return (
    <Card variant="raised" className="ui-group-list">
      <div className="ui-group-list__head">
        <h2>Yêu cầu tham gia{res.data ? ` · ${res.data.totalItems}` : ''}</h2>
        {status === 'PENDING' && items?.length > 0 && (
          <Button variant="soft" size="sm" icon="check" disabled={busy} onClick={approveAll}>Duyệt tất cả</Button>
        )}
      </div>
      <div className="ui-group-list__filters">
        {Object.entries(REQUEST_STATUS).map(([code, label]) => (
          <Chip key={code} selected={status === code} onClick={() => setStatus(code)}>{label}</Chip>
        ))}
      </div>
      <ErrorBox error={res.error} />
      {items?.length === 0 && <p className="ui-list-note">Không có yêu cầu</p>}
      <ul>
        {items?.map((r) => (
          <li key={r.id} className="ui-group-request">
            <Link to={`/users/${r.user.id}`} aria-hidden="true" tabIndex={-1}><Avatar user={r.user} size={56} /></Link>
            <div className="ui-group-request__text">
              <Link to={`/users/${r.user.id}`} className="ui-group-request__name">{r.user.fullName}</Link>
              <div className="ui-group-request__meta">
                {r.user.ratingAvg > 0 && `★ ${Number(r.user.ratingAvg).toFixed(1)} · `}Gửi {timeAgo(r.createdAt)}
              </div>
              {r.message && <p className="ui-group-request__message">{r.message}</p>}
            </div>
            {r.status === 'PENDING' && (
              <div className="ui-group-request__actions">
                <Button size="sm" disabled={busy} onClick={() => review(r.id, 'approve')}>Duyệt</Button>
                <Button variant="secondary" size="sm" disabled={busy} onClick={() => review(r.id, 'reject')}>Từ chối</Button>
              </div>
            )}
          </li>
        ))}
      </ul>
    </Card>
  );
}
