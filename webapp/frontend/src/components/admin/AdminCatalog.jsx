import { useState } from 'react';
import { api } from '../../api/client.js';
import { useToast } from '../../context/ToastContext.jsx';
import { ErrorBox, Pager, useLoad } from '../common.jsx';
import Button from '../ui/Button.jsx';
import Card from '../ui/Card.jsx';
import ConfirmDialog from '../ui/ConfirmDialog.jsx';
import DataTable from '../ui/DataTable.jsx';
import FilePicker, { isAcceptedImage } from '../ui/FilePicker.jsx';
import IconButton from '../ui/IconButton.jsx';
import Select from '../ui/Select.jsx';
import StatusBadge from '../ui/StatusBadge.jsx';
import Tabs from '../ui/Tabs.jsx';
import TextField from '../ui/TextField.jsx';
import AdminHeading from './AdminHeading.jsx';

const KINDS = {
  categories: { tab: 'Danh mục', noun: 'danh mục' },
  brands: { tab: 'Thương hiệu', noun: 'thương hiệu' },
  models: { tab: 'Model', noun: 'model' },
};
const IN_USE = ['IN_USE_BY_POSTS', 'HAS_DEPENDENCIES'];

/** ADM-07 — categories, brands and models (flow 09, screen 4). */
export default function AdminCatalog() {
  const toast = useToast();
  const [kind, setKind] = useState('categories');
  const [page, setPage] = useState(0);
  const [editing, setEditing] = useState(null);
  const [deleting, setDeleting] = useState(null); // { row, refused?: message }
  const [busy, setBusy] = useState(false);
  const res = useLoad(
    () => (kind === 'categories' ? api.get('/admin/categories') : api.get(`/admin/${kind}`, { page, size: 50 })),
    [kind, page],
  );
  const cats = useLoad(() => api.get('/admin/categories'), []);
  const brands = useLoad(() => api.get('/admin/brands', { size: 50 }), []);
  // While another tab loads, the rows of the previous one are still there; they do not fit its columns.
  const [loadedKind, setLoadedKind] = useState(kind);
  if (!res.loading && loadedKind !== kind) setLoadedKind(kind);
  const rows = loadedKind !== kind ? null : kind === 'categories' ? res.data : res.data?.items;

  const reload = () => { res.reload(); cats.reload(); brands.reload(); };
  const act = async (fn, msg) => {
    setBusy(true);
    try {
      await fn();
      toast.push(msg);
      reload();
      return true;
    } catch (e) {
      toast.error(e);
      return false;
    } finally {
      setBusy(false);
    }
  };
  const setActive = (row, isActive) => act(
    () => api.patch(`/admin/${kind}/${row.id}`, { isActive }),
    'Đã cập nhật',
  );

  const remove = async () => {
    const { row } = deleting;
    setBusy(true);
    try {
      await api.del(`/admin/${kind}/${row.id}`);
      toast.push('Đã xóa');
      if (editing?.id === row.id) setEditing(null);
      setDeleting(null);
      reload();
    } catch (e) {
      if (IN_USE.includes(e.code)) setDeleting({ row, refused: e.message });
      else {
        toast.error(e);
        setDeleting(null);
      }
    } finally {
      setBusy(false);
    }
  };

  const nameOf = (list, id) => list?.find((x) => x.id === id)?.name || (id ? `#${id}` : '—');
  const nameColumn = {
    id: 'name', header: KINDS[kind].tab,
    cell: (r) => (
      <span className="ui-admin-cell">
        {r.logoUrl && <img className="ui-admin-logo" src={r.logoUrl} alt="" />}
        <strong>{r.name}</strong>
        {/* TODO(design): the design does not show how a hidden entry looks. */}
        {!r.isActive && <StatusBadge>Đang ẩn</StatusBadge>}
      </span>
    ),
  };
  const detail = {
    categories: [
      { id: 'slug', header: 'Slug', cell: (r) => r.slug, className: 'ui-table__muted' },
      { id: 'parent', header: 'Danh mục cha', cell: (r) => (r.parentId ? nameOf(cats.data, r.parentId) : '—') },
    ],
    brands: [],
    models: [
      { id: 'brand', header: 'Thương hiệu', cell: (r) => nameOf(brands.data?.items, r.brandId) },
      { id: 'category', header: 'Danh mục', cell: (r) => nameOf(cats.data, r.categoryId) },
      // TODO(backend): the design also counts the posts of each model; there is no such number.
      { id: 'year', header: 'Năm ra mắt', cell: (r) => r.releaseYear || '—' },
    ],
  }[kind];
  const columns = [nameColumn, ...detail, {
    id: 'actions', header: <span className="ui-sr-only">Thao tác</span>, className: 'ui-table__actions',
    cell: (r) => (
      <>
        <Button variant="secondary" size="sm" icon="pencil" onClick={() => setEditing(r)}>Sửa</Button>
        <Button variant="secondary" size="sm" icon={r.isActive ? 'eye-off' : 'eye'} disabled={busy} onClick={() => setActive(r, !r.isActive)}>
          {r.isActive ? 'Ẩn' : 'Hiện'}
        </Button>
        <IconButton icon="trash" label={`Xóa ${r.name}`} title="Xóa" size="sm" onClick={() => setDeleting({ row: r })} />
      </>
    ),
  }];

  return (
    <>
      <AdminHeading title="Danh mục & model" />
      <Tabs
        className="ui-admin-tabs" label="Loại dữ liệu" value={kind}
        items={Object.entries(KINDS).map(([id, k]) => ({ id, label: k.tab }))}
        onChange={(next) => { setKind(next); setPage(0); setEditing(null); }}
      />
      <ErrorBox error={res.error} />
      <div className="ui-admin-catalog">
        <div>
          <DataTable label={KINDS[kind].tab} columns={columns} rows={rows} selected={editing?.id} />
          {rows?.length === 0 && <p className="ui-list-note">Chưa có dữ liệu</p>}
          {kind !== 'categories' && <Pager page={loadedKind === kind ? res.data : null} onChange={setPage} />}
        </div>
        <EntryForm
          key={`${kind}:${editing?.id ?? 'new'}`} kind={kind} entry={editing} busy={busy}
          categories={cats.data || []} brands={brands.data?.items || []}
          onCancel={() => setEditing(null)}
          onSubmit={async (body) => {
            const ok = editing
              ? await act(() => api.put(`/admin/${kind}/${editing.id}`, body), 'Đã lưu')
              : await act(() => api.post(`/admin/${kind}`, body), 'Đã tạo');
            if (ok) setEditing(null);
            return ok;
          }}
        />
      </div>

      {deleting && !deleting.refused && (
        <ConfirmDialog
          icon="trash" title={`Xóa “${deleting.row.name}”?`} confirmLabel="Xóa" busy={busy}
          onConfirm={remove} onCancel={() => setDeleting(null)}
        />
      )}
      {deleting?.refused && (
        <ConfirmDialog
          tone="warning" title={`Không thể xóa “${deleting.row.name}”`}
          text={deleting.row.isActive
            ? `${deleting.refused}. Bạn có thể ẩn ${KINDS[kind].noun} này thay vì xóa.`
            : `${deleting.refused}.`}
          confirmLabel={deleting.row.isActive ? `Ẩn ${KINDS[kind].noun}` : 'Đã hiểu'} hideCancel={!deleting.row.isActive}
          busy={busy} onCancel={() => setDeleting(null)}
          onConfirm={async () => {
            if (deleting.row.isActive) await setActive(deleting.row, false);
            setDeleting(null);
          }}
        />
      )}
    </>
  );
}

/** The side panel: adds an entry, or edits the one passed in `entry`. */
function EntryForm({ kind, entry, categories, brands, busy, onSubmit, onCancel }) {
  const toast = useToast();
  const initial = {
    name: entry?.name || '', slug: entry?.slug || '', parentId: entry?.parentId || '',
    brandId: entry?.brandId || '', categoryId: entry?.categoryId || '', releaseYear: entry?.releaseYear || '',
    logoUrl: entry?.logoUrl || null,
  };
  const [form, setForm] = useState(initial);
  const [uploading, setUploading] = useState(false);
  const set = (key) => (e) => setForm((f) => ({ ...f, [key]: e.target.value }));

  const pickLogo = async ([file]) => {
    if (!isAcceptedImage(file)) {
      toast.error({ message: 'Ảnh phải là JPG/PNG/WEBP và tối đa 5 MB.' });
      return;
    }
    setUploading(true);
    try {
      const [uploaded] = await api.upload('BRAND', [file]);
      setForm((f) => ({ ...f, logoUrl: uploaded.url }));
    } catch (e) {
      toast.error(e);
    } finally {
      setUploading(false);
    }
  };

  const submit = async (e) => {
    e.preventDefault();
    const body = {
      categories: { name: form.name, slug: form.slug || null, parentId: form.parentId ? Number(form.parentId) : null },
      brands: { name: form.name, logoUrl: form.logoUrl },
      models: {
        name: form.name, brandId: Number(form.brandId), categoryId: Number(form.categoryId),
        releaseYear: form.releaseYear ? Number(form.releaseYear) : null,
      },
    }[kind];
    if (await onSubmit(body) && !entry) setForm(initial);
  };

  const noun = KINDS[kind].noun;
  return (
    <Card variant="raised" as="form" className="ui-admin-form" onSubmit={submit}>
      <h2>{entry ? 'Sửa' : 'Thêm'} {noun}</h2>
      <TextField label={`Tên ${noun}`} required value={form.name} onChange={set('name')} />
      {kind === 'categories' && (
        <>
          <TextField label="Slug" hint="Tự sinh nếu để trống" value={form.slug} onChange={set('slug')} />
          <Select label="Danh mục cha" value={form.parentId} onChange={set('parentId')}>
            <option value="">— Gốc —</option>
            {categories.filter((c) => !c.parentId && c.id !== entry?.id).map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
          </Select>
        </>
      )}
      {kind === 'models' && (
        <>
          <Select label="Thương hiệu" required value={form.brandId} onChange={set('brandId')}>
            <option value="">—</option>
            {brands.map((b) => <option key={b.id} value={b.id}>{b.name}</option>)}
          </Select>
          <Select label="Danh mục" required value={form.categoryId} onChange={set('categoryId')}>
            <option value="">—</option>
            {categories.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
          </Select>
          <TextField label="Năm ra mắt" type="number" min="1970" max="2100" value={form.releaseYear} onChange={set('releaseYear')} />
        </>
      )}
      {kind === 'brands' && (
        <div className="ui-admin-form__logo">
          {form.logoUrl && <img className="ui-admin-logo" src={form.logoUrl} alt="Logo đã chọn" />}
          <FilePicker onFiles={pickLogo}>
            {(open) => (
              <Button variant="secondary" size="sm" icon="upload" disabled={uploading} onClick={open}>
                {uploading ? 'Đang tải ảnh…' : form.logoUrl ? 'Đổi logo' : 'Tải logo'}
              </Button>
            )}
          </FilePicker>
          {form.logoUrl && <Button variant="ghost-danger" size="sm" onClick={() => setForm({ ...form, logoUrl: null })}>Bỏ logo</Button>}
        </div>
      )}
      <Button type="submit" icon={entry ? 'check' : 'plus'} block disabled={busy || uploading}>{entry ? 'Lưu' : 'Thêm mới'}</Button>
      {entry && <Button variant="secondary" block onClick={onCancel}>Hủy</Button>}
    </Card>
  );
}
