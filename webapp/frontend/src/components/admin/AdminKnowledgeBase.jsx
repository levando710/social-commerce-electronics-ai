import { useState } from 'react';
import { api } from '../../api/client.js';
import { useToast } from '../../context/ToastContext.jsx';
import { dateTime } from '../../utils.js';
import { ErrorBox, useLoad } from '../common.jsx';
import Button from '../ui/Button.jsx';
import Card from '../ui/Card.jsx';
import ConfirmDialog from '../ui/ConfirmDialog.jsx';
import DataTable from '../ui/DataTable.jsx';
import EmptyState from '../ui/EmptyState.jsx';
import FilePicker from '../ui/FilePicker.jsx';
import IconButton from '../ui/IconButton.jsx';
import Modal from '../ui/Modal.jsx';
import StatusBadge from '../ui/StatusBadge.jsx';
import AdminHeading from './AdminHeading.jsx';

const URL = '/admin/knowledge';
// The limit of the backend and of the AI service.
const MAX_CHARS = 100000;
const FILE_NAME = /\.(md|txt)$/i;

/** Chatbot knowledge base (flow 09, screen 6): the guide documents the assistant may answer from. */
export default function AdminKnowledgeBase() {
  const toast = useToast();
  const res = useLoad(() => api.get(URL), []);
  const [busy, setBusy] = useState(false);
  const [viewing, setViewing] = useState(null);
  const [deleting, setDeleting] = useState(null);

  const add = async (files) => {
    setBusy(true);
    let added = 0;
    for (const file of files) {
      try {
        if (!FILE_NAME.test(file.name)) throw new Error('Chỉ nhận file .md hoặc .txt');
        const content = await file.text();
        if (!content.trim() || content.length > MAX_CHARS) {
          throw new Error(`File phải có nội dung và tối đa ${MAX_CHARS.toLocaleString('vi-VN')} ký tự`);
        }
        await api.post(URL, { fileName: file.name, content });
        added += 1;
      } catch (e) {
        toast.error({ ...e, message: `${file.name}: ${e.message}` });
      }
    }
    if (added) toast.push(`Đã thêm ${added} tài liệu`);
    setBusy(false);
    res.reload();
  };

  const reindex = async () => {
    setBusy(true);
    try {
      const result = await api.post('/admin/ai/reindex');
      toast.push(`Đã đồng bộ ${result.indexed} bài đăng và ${result.documents} tài liệu`);
      res.reload();
    } catch (e) {
      toast.error(e);
    } finally {
      setBusy(false);
    }
  };

  const view = async (row) => {
    try {
      setViewing(await api.get(`${URL}/${row.id}`));
    } catch (e) {
      toast.error(e);
    }
  };

  const remove = async () => {
    setBusy(true);
    try {
      await api.del(`${URL}/${deleting.id}`);
      toast.push('Đã xóa tài liệu');
      res.reload();
    } catch (e) {
      toast.error(e);
    } finally {
      setDeleting(null);
      setBusy(false);
    }
  };

  const columns = [
    {
      id: 'title', header: 'Tài liệu',
      cell: (r) => <><strong>{r.title}</strong>{r.fileName && <span className="ui-admin-sub">{r.fileName}</span>}</>,
    },
    { id: 'size', header: 'Số ký tự', cell: (r) => r.characters.toLocaleString('vi-VN') },
    { id: 'at', header: 'Thêm lúc', cell: (r) => dateTime(r.createdAt), className: 'ui-table__muted' },
    {
      id: 'state', header: 'Chatbot',
      cell: (r) => (r.indexedAt
        ? <StatusBadge tone="success">Đang dùng</StatusBadge>
        : <StatusBadge tone="warning">Chờ đồng bộ</StatusBadge>),
    },
    {
      id: 'actions', header: <span className="ui-sr-only">Thao tác</span>, className: 'ui-table__actions',
      cell: (r) => (
        <>
          <Button variant="secondary" size="sm" icon="eye" onClick={() => view(r)}>Xem</Button>
          <IconButton icon="trash" label={`Xóa ${r.title}`} title="Xóa" size="sm" disabled={busy} onClick={() => setDeleting(r)} />
        </>
      ),
    },
  ];

  return (
    <>
      <AdminHeading title="Knowledge Base chatbot">
        <Button variant="secondary" size="sm" icon="refresh" disabled={busy} onClick={reindex}>Đồng bộ lại</Button>
        <FilePicker accept=".md,.txt" multiple onFiles={add}>
          {(open) => <Button size="sm" icon="upload" disabled={busy} onClick={open}>Thêm tài liệu</Button>}
        </FilePicker>
      </AdminHeading>
      <p className="ui-note">
        File .md hoặc .txt. Trợ lý trả lời từ các tài liệu này khi người dùng hỏi cách làm; mỗi mục nên có tiêu đề riêng (## …).
      </p>
      <ErrorBox error={res.error} />
      {res.data?.length === 0 ? (
        <Card variant="raised">
          <EmptyState icon="book" title="Chưa có tài liệu tri thức" text="Thêm file hướng dẫn để trợ lý trả lời được câu hỏi ngoài bài đăng." />
        </Card>
      ) : <DataTable label="Tài liệu tri thức" columns={columns} rows={res.data} />}

      {viewing && (
        <Modal title={viewing.title} width={640} onClose={() => setViewing(null)}>
          <pre className="ui-admin-doc">{viewing.content}</pre>
        </Modal>
      )}
      {deleting && (
        <ConfirmDialog
          icon="trash" title={`Xóa “${deleting.title}”?`} text="Trợ lý sẽ không còn trả lời từ tài liệu này."
          confirmLabel="Xóa" busy={busy} onConfirm={remove} onCancel={() => setDeleting(null)}
        />
      )}
    </>
  );
}
