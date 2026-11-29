import { useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { api } from '../api/client.js';
import { ErrorBox, Pager, useLoad } from '../components/common.jsx';
import BlockedList from '../components/profile/BlockedList.jsx';
import FindPeople, { MAX_QUERY } from '../components/social/FindPeople.jsx';
import UserCard from '../components/social/UserCard.jsx';
import Button from '../components/ui/Button.jsx';
import SearchInput from '../components/ui/SearchInput.jsx';
import Tabs from '../components/ui/Tabs.jsx';
import { useAuth } from '../context/AuthContext.jsx';
import { useToast } from '../context/ToastContext.jsx';
import { invalidateLists } from '../postStore.js';
import './Collections.css';

const EMPTY = {
  friends: 'Chưa có bạn bè. Bạn bè là những người bạn theo dõi và họ cũng theo dõi lại bạn.',
  following: 'Bạn chưa theo dõi ai.',
  followers: 'Chưa có ai theo dõi bạn.',
};

/** "Bạn bè" (flow 03, screen 4): friends, following, followers, blocked people and finding new ones. */
export default function Friends() {
  const { user } = useAuth();
  const [params, setParams] = useSearchParams();
  const urls = {
    friends: '/users/me/friends',
    following: `/users/${user.id}/following`,
    followers: `/users/${user.id}/followers`,
    blocked: '/users/me/blocks',
  };
  const requested = params.get('tab');
  const tab = requested === 'find' || urls[requested] ? requested : 'friends';
  const [q, setQ] = useState('');

  // The counts of the tab labels.
  const counts = useLoad(async () => {
    const entries = await Promise.all(Object.entries(urls).map(async ([key, url]) => [
      key, await api.get(url, { size: 1 }).then((r) => r.totalItems, () => undefined),
    ]));
    return Object.fromEntries(entries);
  }, [user.id]);

  const tabs = [
    { id: 'friends', label: 'Bạn bè' },
    { id: 'following', label: 'Đang theo dõi' },
    { id: 'followers', label: 'Người theo dõi' },
    { id: 'blocked', label: 'Đã chặn' },
    // TODO(design): this tab is not in the design; it holds the people search and the suggestions.
    { id: 'find', label: 'Tìm bạn' },
  ].map((t) => ({ ...t, count: counts.data?.[t.id] }));

  return (
    <>
      <header className="ui-layout__header">
        <h1 className="ui-layout__title">Bạn bè</h1>
        {/* Of the lists only the friends one can search; "Tìm bạn" searches everybody. */}
        {(tab === 'friends' || tab === 'find') && (
          <SearchInput
            size="sm" className="ui-collection__search" value={q} maxLength={MAX_QUERY}
            placeholder={tab === 'find' ? 'Tìm người theo tên…' : 'Tìm theo tên…'}
            onChange={(e) => setQ(e.target.value)}
          />
        )}
      </header>
      <Tabs
        items={tabs} value={tab} label="Danh sách" className="ui-collection__tabs"
        onChange={(id) => { setQ(''); setParams(id === 'friends' ? {} : { tab: id }, { replace: true }); }}
      />
      {tab === 'find' && <FindPeople q={q} onChanged={counts.reload} />}
      {tab === 'blocked' && <BlockedList onChanged={counts.reload} />}
      {urls[tab] && tab !== 'blocked' && (
        <People
          key={tab} url={urls[tab]} q={tab === 'friends' ? q : ''} empty={q && tab === 'friends' ? 'Không tìm thấy ai.' : EMPTY[tab]}
          canUnfollow={tab !== 'followers'} onChanged={counts.reload}
        />
      )}
    </>
  );
}

function People({ url, q, empty, canUnfollow, onChanged }) {
  const toast = useToast();
  const navigate = useNavigate();
  const [page, setPage] = useState(0);
  const [query, setQuery] = useState(q);
  if (q !== query) { setQuery(q); setPage(0); }
  const res = useLoad(() => api.get(url, { q, page, size: 18 }), [url, q, page]);

  const unfollow = async (id) => {
    try {
      await api.del(`/users/${id}/follow`);
      invalidateLists();
      toast.push('Đã bỏ theo dõi');
      res.reload();
      onChanged();
    } catch (e) {
      toast.error(e);
    }
  };
  const message = async (id) => {
    try {
      const c = await api.post('/conversations', { userId: id });
      navigate(`/messages/${c.id}`);
    } catch (e) {
      toast.error(e);
    }
  };

  return (
    <>
      <ErrorBox error={res.error} />
      {res.data?.items.length === 0 && <p className="ui-list-note">{empty}</p>}
      <div className="ui-collection__grid">
        {res.data?.items.map((u) => (
          <UserCard
            key={u.id} user={u}
            // TODO(backend): UserSummary (these lists) has no "bài đang bán" or mutual friends, only the rating.
            sub={u.ratingAvg > 0 ? `★ ${Number(u.ratingAvg).toFixed(1)}` : 'Chưa có đánh giá'}
            actions={(
              <>
                <Button variant="soft" size="sm" icon="message-square" onClick={() => message(u.id)}>Nhắn tin</Button>
                {canUnfollow && <Button variant="secondary" size="sm" onClick={() => unfollow(u.id)}>Bỏ theo dõi</Button>}
              </>
            )}
          />
        ))}
      </div>
      <Pager page={res.data} onChange={setPage} />
    </>
  );
}
