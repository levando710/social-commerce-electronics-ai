import { useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { api } from '../api/client.js';
import { ErrorBox, Field, Pager, useLoad } from '../components/common.jsx';
import { PostFeed } from '../components/FeedPost.jsx';
import { useAuth } from '../context/AuthContext.jsx';
import { CONDITIONS } from '../utils.js';

/** POST-08 — tìm kiếm bài đăng: bộ lọc bên trái, kết quả là bảng tin đã lọc (cùng dạng post, không lưới). */
export default function Search() {
  const [params, setParams] = useSearchParams();
  const get = (k) => params.get(k) || '';
  const [form, setForm] = useState({});
  const categories = useLoad(() => api.get('/categories'), []);
  const brands = useLoad(() => api.get('/brands', { categoryId: get('categoryId') }), [get('categoryId')]);

  useEffect(() => {
    setForm({
      q: get('q'), categoryId: get('categoryId'), brandId: get('brandId'), minPrice: get('minPrice'),
      maxPrice: get('maxPrice'), location: get('location'), sort: get('sort') || 'newest',
      condition: params.getAll('condition'),
    });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [params]);

  const result = useLoad(() => api.get('/posts/search', {
    q: get('q'), categoryId: get('categoryId'), brandId: get('brandId'), minPrice: get('minPrice'),
    maxPrice: get('maxPrice'), location: get('location'), sort: get('sort'), condition: params.getAll('condition'),
    page: get('page') || 0, size: 10,
  }), [params.toString()]);

  const apply = (e) => {
    e?.preventDefault();
    const next = new URLSearchParams();
    Object.entries(form).forEach(([k, v]) => {
      if (Array.isArray(v)) v.forEach((x) => next.append(k, x));
      else if (v) next.set(k, v);
    });
    setParams(next);
  };

  const flatCats = (categories.data || []).flatMap((c) => [c, ...c.children.map((ch) => ({ ...ch, name: '— ' + ch.name }))]);
  // Báo cho phần gợi ý biết người dùng đang tìm gì. Lỗi ở đây không ảnh hưởng tới việc tìm kiếm.
  const { user } = useAuth();
  const q = get('q');
  const categorySlug = flatCats.find((c) => String(c.id) === get('categoryId'))?.slug;
  useEffect(() => {
    if (!user || (!q && !categorySlug)) return;
    api.post('/ai/searches', { query: q.slice(0, 200), categorySlug: categorySlug || null }).catch(() => {});
  }, [user?.id, q, categorySlug]); // eslint-disable-line react-hooks/exhaustive-deps

  const toggleCond = (k) => setForm((f) => ({
    ...f, condition: f.condition?.includes(k) ? f.condition.filter((x) => x !== k) : [...(f.condition || []), k],
  }));

  return (
    <div className="market fb-center" style={{ maxWidth: 1000 }}>
      <aside className="card filters">
        <h2>Tìm bài đăng</h2>
        <form onSubmit={apply}>
          <Field label="Từ khóa (không dấu cũng được)">
            <input value={form.q || ''} maxLength={100} onChange={(e) => setForm({ ...form, q: e.target.value })} placeholder="vd: iphone 13" />
          </Field>
          <Field label="Danh mục">
            <select value={form.categoryId || ''} onChange={(e) => setForm({ ...form, categoryId: e.target.value, brandId: '' })}>
              <option value="">Tất cả</option>
              {flatCats.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
            </select>
          </Field>
          <Field label="Thương hiệu">
            <select value={form.brandId || ''} onChange={(e) => setForm({ ...form, brandId: e.target.value })}>
              <option value="">Tất cả</option>
              {(brands.data || []).map((b) => <option key={b.id} value={b.id}>{b.name}</option>)}
            </select>
          </Field>
          <div className="field-row">
            <Field label="Giá từ">
              <input type="number" min={0} value={form.minPrice || ''} onChange={(e) => setForm({ ...form, minPrice: e.target.value })} />
            </Field>
            <Field label="Đến">
              <input type="number" min={0} value={form.maxPrice || ''} onChange={(e) => setForm({ ...form, maxPrice: e.target.value })} />
            </Field>
          </div>
          <Field label="Tình trạng">
            {Object.entries(CONDITIONS).map(([k, v]) => (
              <label key={k} className="check">
                <input type="checkbox" checked={form.condition?.includes(k) || false} onChange={() => toggleCond(k)} /> {v}
              </label>
            ))}
          </Field>
          <Field label="Khu vực">
            <input value={form.location || ''} onChange={(e) => setForm({ ...form, location: e.target.value })} placeholder="vd: ha noi" />
          </Field>
          <Field label="Sắp xếp">
            <select value={form.sort || 'newest'} onChange={(e) => setForm({ ...form, sort: e.target.value })}>
              <option value="newest">Mới nhất</option>
              <option value="price_asc">Giá tăng dần</option>
              <option value="price_desc">Giá giảm dần</option>
            </select>
          </Field>
          <div className="row">
            <button className="full">Lọc</button>
            <button type="button" className="secondary full" onClick={() => setParams(new URLSearchParams())}>Xóa lọc</button>
          </div>
        </form>
      </aside>

      <section style={{ maxWidth: 640 }}>
        <ErrorBox error={result.error} />
        {result.data && <div className="muted" style={{ marginBottom: 8 }}>{result.data.totalItems} bài đăng phù hợp</div>}
        {result.loading && !result.data ? <div className="card empty">Đang tìm…</div>
          : <PostFeed items={result.data?.items} empty="Không tìm thấy bài đăng phù hợp" />}
        <Pager page={result.data} onChange={(p) => { const n = new URLSearchParams(params); n.set('page', p); setParams(n); window.scrollTo(0, 0); }} />
      </section>
    </div>
  );
}
