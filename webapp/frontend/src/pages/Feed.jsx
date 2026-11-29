import { Link } from 'react-router-dom';
import { api } from '../api/client.js';
import { ErrorBox, LoadMore, useCursorList, useLoad } from '../components/common.jsx';
import { PostFeed } from '../components/FeedPost.jsx';
import { FeedLayout } from '../components/layout/PageLayouts.jsx';
import { MainNav } from '../components/MainNav.jsx';
import Composer from '../components/post/Composer.jsx';
import AiPromptCard from '../components/social/AiPromptCard.jsx';
import ContactRow from '../components/social/ContactRow.jsx';
import FollowSuggestions from '../components/social/FollowSuggestions.jsx';
import UserRow from '../components/social/UserRow.jsx';
import Button from '../components/ui/Button.jsx';
import EmptyState from '../components/ui/EmptyState.jsx';
import GroupAvatar from '../components/ui/GroupAvatar.jsx';
import { useAuth } from '../context/AuthContext.jsx';
import { usePresence } from '../context/RealtimeContext.jsx';
import './Feed.css';

function Contact({ user }) {
  return <ContactRow user={user} online={!!usePresence(user.id)?.online} />;
}

function RightRail() {
  const { user } = useAuth();
  const friends = useLoad(() => (user ? api.get('/users/me/friends', { size: 15 }) : Promise.resolve(null)), [user?.id]);
  const groups = useLoad(() => api.get('/groups', { size: 5 }), []);
  return (
    <div className="ui-rail">
      <AiPromptCard />
      <FollowSuggestions onFriendsChange={friends.reload} />
      {user && (
        <section className="ui-rail__section">
          {/* TODO(design): the search and "..." buttons of this heading have no function, so they are left out. */}
          <h2 className="ui-rail__title">Người liên hệ</h2>
          {friends.data?.items?.length === 0 && <p className="ui-note">Theo dõi chéo nhau để trở thành bạn bè.</p>}
          {friends.data?.items?.map((f) => <Contact key={f.id} user={f} />)}
        </section>
      )}
      {groups.data?.items?.length > 0 && (
        // TODO(design): group suggestions are not in the design; kept at the bottom of the rail (Q5).
        <section className="ui-rail__section">
          <h2 className="ui-rail__title">Gợi ý nhóm</h2>
          {groups.data.items.map((g) => (
            <UserRow
              key={g.id} to={`/groups/${g.id}`} user={{ id: g.id, fullName: g.name }}
              lead={<GroupAvatar group={g} size={36} />}
              sub={`${g.memberCount} thành viên · ${g.privacy === 'PRIVATE' ? 'Riêng tư' : 'Công khai'}`}
            />
          ))}
        </section>
      )}
    </div>
  );
}

const EMPTY_FEED = (
  <EmptyState
    icon="users" title="Bảng tin của bạn đang trống"
    text="Theo dõi người bán hoặc tham gia nhóm để thấy bài mới tại đây."
    actions={(
      <>
        <Button as={Link} to="/groups" variant="soft" icon="users">Khám phá nhóm</Button>
        <Button as={Link} to="/search" icon="shopping-bag">Tới Chợ</Button>
      </>
    )}
  />
);

export default function Feed() {
  const { user } = useAuth();
  const list = useCursorList((cursor) => api.get('/feed', { cursor, size: 10 }), [user?.id], `feed:${user?.id ?? 'guest'}`);
  return (
    <FeedLayout left={<MainNav showGroups />} right={<RightRail />}>
      <Composer />
      <ErrorBox error={list.error} />
      <PostFeed items={list.items} empty={list.waiting ? 'Đang tải bảng tin…' : EMPTY_FEED} />
      <LoadMore list={list} />
    </FeedLayout>
  );
}
