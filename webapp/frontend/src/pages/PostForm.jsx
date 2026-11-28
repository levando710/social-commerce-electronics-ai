import { useEffect, useState } from 'react';
import { useNavigate, useParams, useSearchParams } from 'react-router-dom';
import { api } from '../api/client.js';
import { Avatar, Field, ImageUploader, Loading, invalidateLists, useLoad } from '../components/common.jsx';
import { useAuth } from '../context/AuthContext.jsx';
import { useToast } from '../context/ToastContext.jsx';
import { CONDITIONS } from '../utils.js';

const EMPTY = {
  title: '', description: '', price: '', condition: 'LIKE_NEW', conditionPercent: '', categoryId: '', brandId: '',
  modelId: '', location: '', accessories: '', visibility: 'PUBLIC', groupId: '',
  specs: { cpu: '', ramGb: '', storageGb: '', screenInch: '', batteryHealth: '', color: '' },
};

/** POST-01 / POST-02 — tạo hoặc sửa bài đăng (mỗi bài là một sản phẩm đang bán). */
export default function PostForm() {
  const { id } = useParams();
  const [sp] = useSearchParams();
  const { user } = useAuth();
  const toast = useToast();
  const navigate = useNavigate();
  const [form, setForm] = useState({ ...EMPTY, groupId: sp.get('groupId') || '' });
  const [images, setImages] = useState([]);
  const [busy, setBusy] = useState(false);
  const [loaded, setLoaded] = useState(!id);

  const categories = useLoad(() => api.get('/categories'), []);
  const brands = useLoad(() => api.get('/brands', { categoryId: form.categoryId }), [form.categoryId]);
  const models = useLoad(() => (form.brandId
    ? api.get('/models', { brandId: form.brandId, categoryId: form.categoryId })
    : Promise.resolve([])), [form.brandId, form.categoryId]);
  const groups = useLoad(() => api.get('/groups', { joined: true, size: 50 }), []);

  useEffect(() => {
    if (!id) return;
    api.get(`/posts/${id}`).then((p) => {
      setForm({
        title: p.title, description: p.description || '', price: p.price, condition: p.condition,
        conditionPercent: p.conditionPercent ?? '', categoryId: p.category.id, brandId: p.brand.id,
        modelId: p.model?.id || '', location: p.location || '', accessories: p.accessories || '',
        visibility: p.visibility, groupId: p.group?.id || '', specs: { ...EMPTY.specs, ...p.specs },
      });
      setImages(p.images.map((i) => ({ url: i.url, thumbnailUrl: i.url })));
      setLoaded(true);
    }).catch((e) => { toast.error(e); navigate('/'); });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id]);

  if (!loaded) return <Loading />;
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });
  const setSpec = (k) => (e) => setForm({ ...form, specs: { ...form.specs, [k]: e.target.value } });
  const flatCats = (categories.data || []).flatMap((c) => [c, ...c.children.map((ch) => ({ ...ch, name: '— ' + ch.name }))]);

  const submit = async (e) => {
    e.preventDefault();
    const specs = {};
    Object.entries(form.specs).forEach(([k, v]) => {
      if (v === '' || v === null || v === undefined) return;
      specs[k] = ['ramGb', 'storageGb', 'batteryHealth'].includes(k) ? parseInt(v, 10)
        : k === 'screenInch' ? parseFloat(v) : v;
    });
    const body = {
      title: form.title, description: form.description || null, price: Number(form.price), condition: form.condition,
      conditionPercent: form.conditionPercent === '' ? null : Number(form.conditionPercent),
      categoryId: Number(form.categoryId), brandId: Number(form.brandId), modelId: form.modelId ? Number(form.modelId) : null,
      location: form.location || null, accessories: form.accessories || null, visibility: form.visibility,
      groupId: form.groupId ? Number(form.groupId) : null, specs, imageUrls: images.map((i) => i.url),
    };
    setBusy(true);
    try {
      const post = id ? await api.put(`/posts/${id}`, body) : await api.post('/posts', body);
      invalidateLists();
      toast.push(id ? 'Đã cập nhật bài' : 'Đã đăng bài');
      navigate(`/posts/${post.id}`);
    } catch (err) {
      toast.error(err);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="fb-center" style={{ maxWidth: 680 }}>
      <form className="card" onSubmit={submit}>
        <div className="row between" style={{ borderBottom: '1px solid var(--c-200)', paddingBottom: 12, marginBottom: 12 }}>
          <h2 style={{ margin: 0 }}>{id ? 'Sửa bài đăng' : 'Tạo bài đăng'}</h2>
        </div>
        <div className="row" style={{ marginBottom: 12 }}>
          <Avatar user={user} />
          <div>
            <strong>{user.fullName}</strong>
            <div className="row">
              {!id && (
                <select value={form.groupId} onChange={set('groupId')} style={{ width: 'auto', padding: '2px 8px', fontSize: 13 }}>
                  <option value="">Trang cá nhân</option>
                  {(groups.data?.items || []).map((g) => <option key={g.id} value={g.id}>Nhóm: {g.name}</option>)}
                </select>
              )}
              {!form.groupId && (
                <select value={form.visibility} onChange={set('visibility')} style={{ width: 'auto', padding: '2px 8px', fontSize: 13 }}>
                  <option value="PUBLIC">🌐 Công khai</option>
                  <option value="FRIENDS">👥 Bạn bè</option>
                </select>
              )}
            </div>
          </div>
        </div>

        <Field label="Tiêu đề *">
          <input required maxLength={200} value={form.title} onChange={set('title')} placeholder="vd: iPhone 13 Pro 256GB xanh" />
        </Field>
        <Field label="Mô tả">
          <textarea maxLength={10000} value={form.description} onChange={set('description')} placeholder="Tình trạng máy, bảo hành, lý do bán…" />
        </Field>
        <div className="field-row">
          <Field label="Giá (VNĐ) *">
            <input type="number" required min={1} value={form.price} onChange={set('price')} />
          </Field>
          <Field label="Tình trạng *">
            <select value={form.condition} onChange={set('condition')}>
              {Object.entries(CONDITIONS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
            </select>
          </Field>
          <Field label="Độ mới (%)">
            <input type="number" min={0} max={100} value={form.conditionPercent} onChange={set('conditionPercent')} />
          </Field>
        </div>
        <div className="field-row">
          <Field label="Danh mục *">
            <select required value={form.categoryId} onChange={(e) => setForm({ ...form, categoryId: e.target.value, brandId: '', modelId: '' })}>
              <option value="">— Chọn —</option>
              {flatCats.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
            </select>
          </Field>
          <Field label="Thương hiệu *">
            <select required value={form.brandId} onChange={(e) => setForm({ ...form, brandId: e.target.value, modelId: '' })}>
              <option value="">— Chọn —</option>
              {(brands.data || []).map((b) => <option key={b.id} value={b.id}>{b.name}</option>)}
            </select>
          </Field>
          <Field label="Model">
            <select value={form.modelId} onChange={set('modelId')}>
              <option value="">— Không chọn —</option>
              {(models.data || []).map((m) => <option key={m.id} value={m.id}>{m.name}</option>)}
            </select>
          </Field>
        </div>
        <Field label="Thông số">
          <div className="field-row">
            <input placeholder="CPU" value={form.specs.cpu} onChange={setSpec('cpu')} />
            <input placeholder="RAM (GB)" type="number" min={1} value={form.specs.ramGb} onChange={setSpec('ramGb')} />
            <input placeholder="Bộ nhớ (GB)" type="number" min={1} value={form.specs.storageGb} onChange={setSpec('storageGb')} />
            <input placeholder="Màn hình (inch)" type="number" step="0.1" min={0} value={form.specs.screenInch} onChange={setSpec('screenInch')} />
            <input placeholder="Pin (%)" type="number" min={0} max={100} value={form.specs.batteryHealth} onChange={setSpec('batteryHealth')} />
            <input placeholder="Màu" value={form.specs.color} onChange={setSpec('color')} />
          </div>
        </Field>
        <div className="field-row">
          <Field label="Khu vực"><input maxLength={100} value={form.location} onChange={set('location')} /></Field>
          <Field label="Phụ kiện kèm theo"><input maxLength={500} value={form.accessories} onChange={set('accessories')} /></Field>
        </div>
        <Field label="Ảnh sản phẩm * (1–10, ảnh đầu là ảnh bìa)">
          <ImageUploader purpose="POST" value={images} onChange={setImages} max={10} />
        </Field>
        <button className="full" disabled={busy}>{busy ? 'Đang lưu…' : id ? 'Lưu thay đổi' : 'Đăng'}</button>
      </form>
    </div>
  );
}
