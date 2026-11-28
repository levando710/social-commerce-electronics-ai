import { useState } from 'react';
import { api } from '../api/client.js';
import { money } from '../utils.js';

const WARNINGS = {
  rough_category: 'Ngành hàng này mô hình đoán còn kém, chỉ nên xem như tham khảo rất thô.',
  unknown_brand: 'Mô hình ít gặp thương hiệu này nên con số kém tin cậy.',
  unknown_model: 'Không nhận ra dòng máy, ước lượng chỉ dựa vào thương hiệu và thông số.',
  few_similar: 'Có rất ít tin cùng dòng máy để học.',
  poor_condition: 'Mô hình chỉ học từ máy còn hoạt động, máy hỏng thường rẻ hơn nhiều.',
};
const MISSING = {
  cpuFamily: 'CPU', ramGb: 'RAM', storageGb: 'dung lượng', style: 'kiểu đeo', connectivity: 'kết nối',
};

/** Gợi ý giá rao bán cho bài đang soạn. Không tự điền: người bán quyết định. */
export default function PriceHint({ listing, onUse }) {
  const [state, setState] = useState(null);
  // Kết quả chỉ còn đúng khi bài chưa đổi.
  const key = JSON.stringify(listing);
  const current = state?.key === key ? state : null;
  const ready = listing.categorySlug && listing.title.trim();

  const ask = async () => {
    setState({ key, loading: true });
    try {
      setState({ key, data: await api.post('/ai/price-estimate', listing) });
    } catch (err) {
      setState({ key, error: err.message });
    }
  };

  const data = current?.data;
  return (
    <div style={{ marginBottom: 12 }}>
      <button type="button" className="secondary small" onClick={ask} disabled={!ready || current?.loading}>
        {current?.loading ? 'Đang ước lượng…' : 'Gợi ý giá'}
      </button>
      {!ready && <span className="muted" style={{ marginLeft: 8, fontSize: 13 }}>Chọn danh mục và nhập tiêu đề trước.</span>}
      {current?.error && <p className="muted">{current.error}</p>}
      {data && !data.available && <p className="muted">Chưa có gợi ý giá cho danh mục này.</p>}
      {data?.available && !data.enough && (
        <p style={{ fontSize: 14 }}>
          Chưa đủ thông tin để ước lượng. Hãy ghi rõ dòng máy trong tiêu đề
          {data.unknownBrand ? ', chọn thương hiệu' : ''}
          {data.missingSpecs.length > 0 ? ` hoặc nhập ${data.missingSpecs.map((m) => MISSING[m]).join(', ')}` : ''}.
        </p>
      )}
      {data?.available && data.enough && (
        <div style={{ border: '1px solid var(--c-200)', borderRadius: 8, padding: 10, marginTop: 8, fontSize: 14 }}>
          <div className="row between">
            <strong>Khoảng {money(data.low)} – {money(data.high)}</strong>
            <button type="button" className="secondary small" onClick={() => onUse(data.price)}>Dùng {money(data.price)}</button>
          </div>
          <div className="muted" style={{ fontSize: 13 }}>
            Ước lượng từ giá rao bán của {data.trainedRows.toLocaleString('vi-VN')} tin công khai, không phải giá đã giao dịch.
            Trên dữ liệu kiểm tra, một nửa số tin lệch không quá {Math.round(data.medianError * 100)}%;
            khoảng trên chứa đúng giá khoảng {Math.round(data.rangeCoverage * 100)}% số tin.
            {data.similarCount > 0 && ` Có ${data.similarCount} tin cùng dòng máy.`}
          </div>
          {data.missingSpecs.length > 0 && (
            <div style={{ fontSize: 13 }}>Nhập thêm {data.missingSpecs.map((m) => MISSING[m]).join(', ')} để sát hơn.</div>
          )}
          {data.warnings.map((w) => <div key={w} style={{ fontSize: 13 }}>⚠ {WARNINGS[w]}</div>)}
        </div>
      )}
    </div>
  );
}
