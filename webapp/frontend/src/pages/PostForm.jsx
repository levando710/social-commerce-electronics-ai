import { useEffect, useState } from 'react';
import { useNavigate, useParams, useSearchParams } from 'react-router-dom';
import { api } from '../api/client.js';
import { Avatar, Field, ImageUploader, Loading, invalidateLists, useLoad } from '../components/common.jsx';
import { useAuth } from '../context/AuthContext.jsx';
import { useToast } from '../context/ToastContext.jsx';
import PriceHint from '../components/PriceHint.jsx';
import { SPEC_FIELDS, readSpecs } from '../specs.js';
import { CONDITIONS } from '../utils.js';

const EMPTY = {
  title: '', description: '', price: '', condition: 'LIKE_NEW', conditionPercent: '', categoryId: '', brandId: '',
  categorySlug: '', modelId: '', location: '', accessories: '', visibility: 'PUBLIC', groupId: '',
  specs: {},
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
        conditionPercent: p.conditionPercent ?? '', categoryId: p.category.id, categorySlug: p.category.slug, brandId: p.brand.id,
        modelId: p.model?.id || '', location: p.location || '', accessories: p.accessories || '',
        visibility: p.visibility, groupId: p.group?.id || '', specs: { ...p.specs },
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
  const specFields = SPEC_FIELDS[form.categorySlug] || [];

  const submit = async (e) => {
    e.preventDefault();
    const specs = readSpecs(form.specs, form.categorySlug);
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
            <select required value={form.categoryId} onChange={(e) => {
              const categoryId = e.target.value;
              const category = flatCats.find((c) => String(c.id) === categoryId);
              setForm({ ...form, categoryId, categorySlug: category?.slug || '', brandId: '', modelId: '' });
            }}>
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
        {specFields.length > 0 ? (
          <fieldset style={{ border: 0, padding: 0, margin: '0 0 12px' }}>
            <legend style={{ fontWeight: 600, fontSize: 14, marginBottom: 6 }}>Thông số (bỏ trống nếu không rõ)</legend>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(190px, 1fr))', gap: 10 }}>
              {specFields.map(({ key, label, options, number, min, max, step, hint }) => (
                <label key={key} style={{ fontSize: 13 }}>
                  {label}
                  {options ? (
                    <select value={String(form.specs[key] ?? '')} onChange={setSpec(key)}>
                      <option value="">Chưa xác định</option>
                      {options.map(([value, text]) => <option key={value} value={value}>{text}</option>)}
                    </select>
                  ) : (
                    <input type={number ? 'number' : 'text'} min={min} max={max} step={step} placeholder={hint}
                      maxLength={number ? undefined : 120} value={form.specs[key] ?? ''} onChange={setSpec(key)} />
                  )}
                </label>
              ))}
            </div>
          </fieldset>
        ) : <p className="muted">Chọn danh mục để nhập thông số.</p>}
        <PriceHint
          listing={{
            categorySlug: form.categorySlug,
            title: form.title,
            description: form.description || null,
            brand: (brands.data || []).find((b) => String(b.id) === String(form.brandId))?.name || null,
            model: (models.data || []).find((m) => String(m.id) === String(form.modelId))?.name || null,
            condition: form.condition,
            conditionPercent: form.conditionPercent === '' ? null : Number(form.conditionPercent),
            specs: readSpecs(form.specs, form.categorySlug),
          }}
          onUse={(price) => setForm((current) => ({ ...current, price }))}
        />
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
