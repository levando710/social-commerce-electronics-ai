import { useState } from 'react';
import { api } from '../../api/client.js';
import { useDebounced } from '../../hooks/useDebounced.js';
import { ErrorBox, Loading, Pager, useLoad } from '../common.jsx';
import Button from '../ui/Button.jsx';
import EmptyState from '../ui/EmptyState.jsx';
import FollowButton from './FollowButton.jsx';
import UserCard from './UserCard.jsx';
import { peopleContext } from './peopleContext.js';

// The limits of GET /users/search.
const MIN_QUERY = 2;
export const MAX_QUERY = 100;
const PAGE_SIZE = 18;

/** "Tìm bạn": people found by name; suggestions while there is nothing to search for. */
export default function FindPeople({ q, onChanged }) {
  // NFC, as the server counts: a decomposed "ế" is one character, not three.
  const term = useDebounced(q.normalize('NFC').trim().replace(/\s+/g, ' '));
  const length = [...term].length;
  // A new term is a new component: it starts on page 1, and a late answer of an older term is dropped with it.
  if (length >= MIN_QUERY) return <Results key={term} term={term} onChanged={onChanged} />;
  return (
    <>
      {length > 0 && <p className="ui-note ui-collection__hint">Nhập ít nhất {MIN_QUERY} ký tự để tìm.</p>}
      <Suggestions onChanged={onChanged} />
    </>
  );
}

function Results({ term, onChanged }) {
  const [page, setPage] = useState(0);
  const res = useLoad(() => api.get('/users/search', { q: term, page, size: PAGE_SIZE }), [term, page]);
  return (
    <Loaded res={res}>
      {(data) => (data.totalItems === 0
        ? <EmptyState icon="search" title="Không tìm thấy ai" text="Thử một tên khác, gõ có dấu hay không dấu đều được." />
        : (
          <>
            <People items={data.items} onChanged={onChanged} />
            <Pager page={data} onChange={setPage} />
          </>
        ))}
    </Loaded>
  );
}

function Suggestions({ onChanged }) {
  const res = useLoad(() => api.get('/users/suggestions', { size: PAGE_SIZE }), []);
  return (
    <Loaded res={res}>
      {(items) => (items.length === 0
        ? <EmptyState icon="users" title="Chưa có gợi ý" text="Tìm theo tên để theo dõi thêm người." />
        : (
          <section>
            <h2 className="ui-collection__subtitle">Gợi ý theo dõi</h2>
            <People items={items} onChanged={onChanged} />
          </section>
        ))}
    </Loaded>
  );
}

/** Loading and error (with retry) states around the data of `res`. */
function Loaded({ res, children }) {
  if (res.loading && !res.data) return <Loading />;
  if (res.error) {
    return (
      <>
        <ErrorBox error={res.error} />
        <div className="ui-pager">
          <Button variant="secondary" size="sm" icon="refresh" onClick={res.reload}>Thử lại</Button>
        </div>
      </>
    );
  }
  return res.data ? children(res.data) : null;
}

function People({ items, onChanged }) {
  return (
    <div className="ui-collection__grid">
      {items.map((person) => (
        <UserCard
          key={person.id} user={person} sub={peopleContext(person)}
          actions={<FollowButton person={person} onChange={onChanged} />}
        />
      ))}
    </div>
  );
}
