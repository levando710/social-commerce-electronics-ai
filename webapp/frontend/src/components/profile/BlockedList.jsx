import { useState } from 'react';
import { api } from '../../api/client.js';
import { useToast } from '../../context/ToastContext.jsx';
import { dateOnly } from '../../utils.js';
import { ErrorBox, Pager, useLoad } from '../common.jsx';
import UserRow from '../social/UserRow.jsx';
import Alert from '../ui/Alert.jsx';
import Button from '../ui/Button.jsx';
import Card from '../ui/Card.jsx';
import { invalidateLists } from '../../postStore.js';

/**
 * People I blocked (BLK-02, BLK-03). Shown in the settings and as a tab of the friends screen.
 * `title` adds the heading with the count; `onChanged` runs after an unblock.
 */
export default function BlockedList({ title = false, onChanged }) {
  const toast = useToast();
  const [page, setPage] = useState(0);
  const res = useLoad(() => api.get('/users/me/blocks', { page, size: 20 }), [page]);

  const unblock = async (id) => {
    try {
      await api.del(`/users/${id}/block`);
      invalidateLists();
      toast.push('Đã bỏ chặn');
      res.reload();
      onChanged?.();
    } catch (e) {
      toast.error(e);
    }
  };

  return (
    <Card variant="panel">
      {title && <h2 className="ui-panel-title">Đã chặn{res.data && ` (${res.data.totalItems})`}</h2>}
      <ErrorBox error={res.error} />
      {res.data?.items.length === 0 && <p className="ui-note">Bạn chưa chặn ai.</p>}
      {res.data?.items.map((b) => (
        <UserRow
          key={b.user.id} user={b.user} to={null} sub={`Chặn ngày ${dateOnly(b.blockedAt)}`}
          action={<Button variant="secondary" size="sm" onClick={() => unblock(b.user.id)}>Bỏ chặn</Button>}
        />
      ))}
      <Pager page={res.data} onChange={setPage} />
      <Alert tone="warning" title="Bỏ chặn không tự theo dõi lại" className="ui-panel-alert">
        Hai bên cần theo dõi lại nếu muốn là bạn bè.
      </Alert>
    </Card>
  );
}
