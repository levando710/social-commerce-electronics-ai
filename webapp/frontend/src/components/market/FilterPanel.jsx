import { useEffect, useState } from 'react';
import { api } from '../../api/client.js';
import { CONDITIONS } from '../../utils.js';
import { useLoad } from '../common.jsx';
import SideNav, { NavItem } from '../layout/SideNav.jsx';
import Button from '../ui/Button.jsx';
import Chip from '../ui/Chip.jsx';
import MoneyField from '../ui/MoneyField.jsx';
import SearchInput from '../ui/SearchInput.jsx';
import Select from '../ui/Select.jsx';
import TextField from '../ui/TextField.jsx';
import './FilterPanel.css';

const FIELDS = ['q', 'categoryId', 'brandId', 'modelId', 'minPrice', 'maxPrice', 'location', 'sort'];

export function filtersFrom(params) {
  const filters = Object.fromEntries(FIELDS.map((k) => [k, params.get(k) || '']));
  return { ...filters, sort: filters.sort || 'newest', condition: params.getAll('condition') };
}

export const badPriceRange = (f) => f.minPrice !== '' && f.maxPrice !== '' && Number(f.minPrice) > Number(f.maxPrice);

function toParams(filters) {
  const next = new URLSearchParams();
  [...FIELDS, 'condition'].forEach((k) => {
    const value = filters[k];
    if (Array.isArray(value)) value.forEach((x) => next.append(k, x));
    else if (value && !(k === 'sort' && value === 'newest')) next.set(k, value);
  });
  return next;
}

/**
 * The marketplace sidebar (flow 05, screen 1). The URL holds the applied filters: choices apply at once,
 * typed values on Enter or when the field is left. `categories` is the flattened list.
 */
export default function FilterPanel({ params, setParams, categories }) {
  const [form, setForm] = useState(() => filtersFrom(params));
  useEffect(() => { setForm(filtersFrom(params)); }, [params]);

  // The lists follow the draft, so that a choice shows its brands and models at once.
  const brands = useLoad(() => api.get('/brands', { categoryId: form.categoryId }), [form.categoryId]);
  const models = useLoad(() => (form.brandId
    ? api.get('/models', { brandId: form.brandId, categoryId: form.categoryId })
    : Promise.resolve([])), [form.brandId, form.categoryId]);

  const commit = (values) => {
    const next = { ...form, ...values };
    setForm(next);
    if (badPriceRange(next)) return; // shown under the fields, nothing is requested
    const query = toParams(next);
    // Unchanged filters keep the current page of results.
    if (query.toString() !== toParams(filtersFrom(params)).toString()) setParams(query);
  };
  const typed = (key, value) => setForm((f) => ({ ...f, [key]: value }));
  const leave = () => commit({});
  const toggleCondition = (k) => commit({
    condition: form.condition.includes(k) ? form.condition.filter((x) => x !== k) : [...form.condition, k],
  });
  const invalid = badPriceRange(form);
  const priceProps = (key, label) => ({
    value: form[key], onValue: (v) => typed(key, v), onBlur: leave, 'aria-invalid': invalid || undefined,
    className: invalid ? 'ui-filters__price--error' : undefined, 'aria-label': label,
  });

  return (
    <form className="ui-filters" onSubmit={(e) => { e.preventDefault(); commit({}); }} noValidate>
      <h1 className="ui-filters__title">Chợ</h1>
      <SearchInput
        placeholder="Tìm trong Chợ" maxLength={100} value={form.q}
        onChange={(e) => typed('q', e.target.value)} onBlur={leave}
      />
      <SideNav className="ui-filters__nav" aria-label="Chợ">
        <NavItem to="/search" active icon="shopping-bag" label="Duyệt tất cả" />
        {/* TODO(backend): the search has no "people I follow" parameter, so that entry is hidden. */}
        <NavItem to="/posts/new" active={false} icon="plus" label="Tạo bài niêm yết" />
      </SideNav>

      <div className="ui-filters__head">
        <h2>Bộ lọc</h2>
        <Button variant="ghost" size="sm" onClick={() => setParams(new URLSearchParams())}>Xóa lọc</Button>
      </div>
      {/* TODO(design): the design picks the area from a list; the search takes free text. */}
      <TextField
        label="Khu vực" placeholder="vd: ha noi" value={form.location}
        onChange={(e) => typed('location', e.target.value)} onBlur={leave}
      />
      <Select
        label="Danh mục" value={form.categoryId}
        onChange={(e) => commit({ categoryId: e.target.value, brandId: '', modelId: '' })}
      >
        <option value="">Tất cả</option>
        {categories.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
      </Select>
      <div className="ui-filters__pair">
        <Select label="Thương hiệu" value={form.brandId} onChange={(e) => commit({ brandId: e.target.value, modelId: '' })}>
          <option value="">Tất cả</option>
          {(brands.data || []).map((b) => <option key={b.id} value={b.id}>{b.name}</option>)}
        </Select>
        <Select label="Model" value={form.modelId} disabled={!form.brandId} onChange={(e) => commit({ modelId: e.target.value })}>
          <option value="">Tất cả</option>
          {(models.data || []).map((m) => <option key={m.id} value={m.id}>{m.name}</option>)}
        </Select>
      </div>

      <fieldset className="ui-filters__group">
        <legend>Giá (VNĐ)</legend>
        <div className="ui-filters__pair">
          <MoneyField placeholder="Từ" {...priceProps('minPrice', 'Giá từ')} />
          <MoneyField placeholder="Đến" {...priceProps('maxPrice', 'Giá đến')} />
        </div>
        {invalid && <p className="ui-filters__error" role="alert">Giá “Từ” phải nhỏ hơn giá “Đến”.</p>}
      </fieldset>

      <fieldset className="ui-filters__group">
        <legend>Tình trạng</legend>
        <div className="ui-filters__chips">
          {Object.entries(CONDITIONS).map(([k, label]) => (
            <Chip key={k} selected={form.condition.includes(k)} onClick={() => toggleCondition(k)}>{label}</Chip>
          ))}
        </div>
      </fieldset>
      <Select label="Sắp xếp" value={form.sort} onChange={(e) => commit({ sort: e.target.value })}>
        <option value="newest">Mới nhất</option>
        <option value="price_asc">Giá tăng dần</option>
        <option value="price_desc">Giá giảm dần</option>
      </Select>
      {/* Lets Enter submit a form with several fields. */}
      <button type="submit" className="ui-sr-only" tabIndex={-1}>Lọc</button>
    </form>
  );
}
