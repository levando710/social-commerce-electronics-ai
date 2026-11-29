import { useEffect, useRef, useState } from 'react';
import { useLocation, useNavigate, useParams, useSearchParams } from 'react-router-dom';
import { api } from '../api/client.js';
import { Loading, invalidateLists, useLoad } from '../components/common.jsx';
import OcrScanModal from '../components/post/OcrScanModal.jsx';
import PostPreview from '../components/post/PostPreview.jsx';
import PriceSuggestion from '../components/post/PriceSuggestion.jsx';
import Avatar from '../components/ui/Avatar.jsx';
import Button from '../components/ui/Button.jsx';
import IconButton from '../components/ui/IconButton.jsx';
import MoneyField from '../components/ui/MoneyField.jsx';
import PopoverMenu from '../components/ui/PopoverMenu.jsx';
import RadioCard from '../components/ui/RadioCard.jsx';
import Select from '../components/ui/Select.jsx';
import TextArea from '../components/ui/TextArea.jsx';
import TextField from '../components/ui/TextField.jsx';
import UploadTiles from '../components/ui/UploadTiles.jsx';
import { useAuth } from '../context/AuthContext.jsx';
import { useToast } from '../context/ToastContext.jsx';
import { FEATURES } from '../features.js';
import { SPEC_FIELDS, readSpecs } from '../specs.js';
import { CONDITIONS } from '../utils.js';
import './PostForm.css';

const EMPTY = {
  title: '', description: '', price: '', condition: 'LIKE_NEW', conditionPercent: '', categoryId: '', brandId: '',
  categorySlug: '', modelId: '', location: '', accessories: '', visibility: 'PUBLIC', groupId: '',
  specs: {},
};
const MAX_IMAGES = 10;

function validate(form, images) {
  const errors = {};
  if (!images.length) errors.images = `Cần ít nhất 1 ảnh (tối đa ${MAX_IMAGES}).`;
  if (!form.title.trim()) errors.title = 'Vui lòng nhập tiêu đề.';
  if (!(Number(form.price) > 0)) errors.price = 'Giá phải lớn hơn 0.';
  if (!form.categoryId) errors.categoryId = 'Vui lòng chọn danh mục.';
  if (!form.brandId) errors.brandId = 'Vui lòng chọn thương hiệu.';
  return errors;
}

/** POST-01 / POST-02 — tạo hoặc sửa bài đăng (mỗi bài là một sản phẩm đang bán). */
export default function PostForm() {
  const { id } = useParams();
  const [sp] = useSearchParams();
  // Another post (or "new" reached from an edit) starts from a clean form.
  return <Editor key={id || `new-${sp.get('groupId') || ''}`} id={id} />;
}

function Editor({ id }) {
  const [sp] = useSearchParams();
  const { user } = useAuth();
  const toast = useToast();
  const navigate = useNavigate();
  const location = useLocation();
  const [form, setForm] = useState({ ...EMPTY, groupId: sp.get('groupId') || '' });
  const [images, setImages] = useState([]);
  const [saved, setSaved] = useState(null); // the post being edited
  const [uploading, setUploading] = useState(false);
  const [busy, setBusy] = useState(false);
  const [attempted, setAttempted] = useState(false);
  const [scanning, setScanning] = useState(false);
  const [loaded, setLoaded] = useState(!id);
  const priceInput = useRef(null);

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
      setSaved(p);
      setLoaded(true);
    }).catch((e) => { toast.error(e); navigate('/'); });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id]);

  // The "AI gợi ý giá" entry of the composer lands on the price (Q11).
  useEffect(() => {
    if (!loaded || location.hash !== '#price') return;
    priceInput.current?.focus({ preventScroll: true });
    priceInput.current?.scrollIntoView({ block: 'center' });
  }, [loaded, location.hash]);

  if (!loaded) return <Loading />;
  const patch = (values) => setForm((current) => ({ ...current, ...values }));
  const set = (k) => (e) => patch({ [k]: e.target.value });
  const setSpec = (k) => (e) => {
    const { value } = e.target;
    setForm((current) => ({ ...current, specs: { ...current.specs, [k]: value } }));
  };
  const flatCats = (categories.data || []).flatMap((c) => [c, ...c.children.map((ch) => ({ ...ch, name: '— ' + ch.name }))]);
  const specFields = SPEC_FIELDS[form.categorySlug] || [];
  const specs = readSpecs(form.specs, form.categorySlug);
  const errors = attempted ? validate(form, images) : {};
  const groupName = form.groupId
    ? (groups.data?.items || []).find((g) => String(g.id) === String(form.groupId))?.name
      || saved?.group?.name || `#${form.groupId}`
    : null;
  const leave = () => (location.key === 'default' ? navigate('/') : navigate(-1));

  const submit = async (e) => {
    e.preventDefault();
    const element = e.currentTarget;
    setAttempted(true);
    if (Object.keys(validate(form, images)).length) return;
    // The form has noValidate so that the messages above come first; the rest is checked by the browser.
    if (!element.reportValidity()) return;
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

  const targets = [
    { id: 'me', label: 'Trang cá nhân', icon: 'user', onSelect: () => patch({ groupId: '' }) },
    ...(groups.data?.items || []).map((g) => ({
      id: `g${g.id}`, label: `Nhóm ${g.name}`, icon: 'users', onSelect: () => patch({ groupId: String(g.id) }),
    })),
  ];

  return (
    <div className="ui-postform">
      <form className="ui-postform__side" onSubmit={submit} noValidate>
        <header className="ui-postform__head">
          <IconButton icon="x" label="Thoát" size="sm" onClick={leave} />
          <h1>{id ? 'Sửa bài đăng' : 'Bài niêm yết mới'}</h1>
        </header>

        <div className="ui-postform__author">
          <Avatar user={user} />
          <div>
            <strong>{user.fullName}</strong>
            <span>Đăng vào: {groupName ? `Nhóm ${groupName}` : 'Trang cá nhân'}</span>
          </div>
          {!id && (
            <PopoverMenu
              label="Đăng vào" items={targets} className="ui-postform__target"
              trigger={(props) => <Button variant="secondary" size="sm" icon="chevron-down" {...props}>Đổi</Button>}
            />
          )}
        </div>

        <fieldset className="ui-postform__images">
          <legend className="ui-postform__heading">Ảnh sản phẩm · 1–{MAX_IMAGES} ảnh</legend>
          <UploadTiles
            compact purpose="POST" value={images} onChange={setImages} max={MAX_IMAGES}
            onBusyChange={setUploading} invalid={!!errors.images}
          />
          {errors.images && <p className="ui-postform__error" role="alert">{errors.images}</p>}
        </fieldset>

        {/* TODO(backend): no OCR API. */}
        {FEATURES.ocr && (
          <Button variant="soft" icon="scan" block onClick={() => setScanning(true)}>Quét thông số từ ảnh (OCR)</Button>
        )}
        <hr className="ui-postform__divider" />

        <TextField label="Tiêu đề" required maxLength={200} value={form.title} onChange={set('title')}
          placeholder="vd: iPhone 13 Pro 256GB xanh" error={errors.title} />
        <Select label="Danh mục" required value={form.categoryId} error={errors.categoryId} onChange={(e) => {
          const categoryId = e.target.value;
          const category = flatCats.find((c) => String(c.id) === categoryId);
          patch({ categoryId, categorySlug: category?.slug || '', brandId: '', modelId: '' });
        }}>
          <option value="">— Chọn —</option>
          {flatCats.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
        </Select>
        <div className="ui-postform__pair">
          <Select label="Thương hiệu" required value={form.brandId} error={errors.brandId}
            onChange={(e) => patch({ brandId: e.target.value, modelId: '' })}>
            <option value="">— Chọn —</option>
            {(brands.data || []).map((b) => <option key={b.id} value={b.id}>{b.name}</option>)}
          </Select>
          <Select label="Model" value={form.modelId} onChange={set('modelId')}>
            <option value="">— Không chọn —</option>
            {(models.data || []).map((m) => <option key={m.id} value={m.id}>{m.name}</option>)}
          </Select>
        </div>

        <h2 className="ui-postform__heading">Thông số</h2>
        {specFields.length > 0 ? (
          <div className="ui-postform__pair">
            {specFields.map(({ key, label, options, number, min, max, step, hint }) => (options ? (
              <Select key={key} label={label} value={String(form.specs[key] ?? '')} onChange={setSpec(key)}>
                <option value="">Chưa xác định</option>
                {options.map(([value, text]) => <option key={value} value={value}>{text}</option>)}
              </Select>
            ) : (
              <TextField key={key} label={label} type={number ? 'number' : 'text'} min={min} max={max} step={step}
                placeholder={hint} maxLength={number ? undefined : 120} value={form.specs[key] ?? ''} onChange={setSpec(key)} />
            )))}
          </div>
        ) : <p className="ui-note ui-postform__note">Chọn danh mục để nhập thông số.</p>}

        <div className="ui-postform__pair">
          <Select label="Tình trạng" value={form.condition} onChange={set('condition')}>
            {Object.entries(CONDITIONS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
          </Select>
          <TextField label="Độ mới (%)" type="number" min={0} max={100} value={form.conditionPercent}
            onChange={set('conditionPercent')} />
        </div>

        <MoneyField label="Giá (VNĐ)" required inputRef={priceInput} value={form.price}
          onValue={(price) => patch({ price })} error={errors.price} />
        <PriceSuggestion
          listing={{
            categorySlug: form.categorySlug,
            title: form.title,
            description: form.description || null,
            brand: (brands.data || []).find((b) => String(b.id) === String(form.brandId))?.name || null,
            model: (models.data || []).find((m) => String(m.id) === String(form.modelId))?.name || null,
            condition: form.condition,
            conditionPercent: form.conditionPercent === '' ? null : Number(form.conditionPercent),
            specs,
          }}
          onUse={(price) => patch({ price })}
        />

        <div className="ui-postform__pair">
          <TextField label="Khu vực" icon="map-pin" maxLength={100} value={form.location} onChange={set('location')} />
          <TextField label="Phụ kiện kèm theo" maxLength={500} value={form.accessories} onChange={set('accessories')} />
        </div>
        <TextArea label="Mô tả" maxLength={10000} rows={3} value={form.description} onChange={set('description')}
          placeholder="Tình trạng máy, bảo hành, lý do bán…" />

        {/* A post in a group is always public. */}
        {!form.groupId && (
          <fieldset className="ui-postform__audience">
            <legend className="ui-postform__heading">Ai có thể xem bài này?</legend>
            <RadioCard name="visibility" icon="globe" title="Công khai" description="Mọi người, kể cả khách"
              checked={form.visibility === 'PUBLIC'} onChange={() => patch({ visibility: 'PUBLIC' })} />
            <RadioCard name="visibility" icon="users" title="Bạn bè" description="Chỉ người theo dõi chéo với bạn"
              checked={form.visibility === 'FRIENDS'} onChange={() => patch({ visibility: 'FRIENDS' })} />
          </fieldset>
        )}

        <Button type="submit" icon="send" block disabled={busy || uploading || Object.keys(errors).length > 0}>
          {busy ? 'Đang lưu…' : id ? 'Lưu' : 'Đăng'}
        </Button>
      </form>

      <div className="ui-postform__preview">
        <PostPreview
          form={form} specs={specs} user={user} image={images[0]?.url} status={saved?.status}
          audience={form.groupId ? 'Nhóm' : form.visibility === 'FRIENDS' ? 'Bạn bè' : 'Công khai'}
        />
      </div>

      {scanning && (
        // TODO(backend): pass `recognize` once an OCR API exists.
        <OcrScanModal
          onClose={() => setScanning(false)}
          onFill={(rows) => {
            patch({ specs: { ...form.specs, ...Object.fromEntries(rows.map((r) => [r.key, r.value])) } });
            setScanning(false);
          }}
        />
      )}
    </div>
  );
}
