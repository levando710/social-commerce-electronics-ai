import { useState } from 'react';
import { api } from '../../api/client.js';
import { money } from '../../utils.js';
import Alert from '../ui/Alert.jsx';
import Button from '../ui/Button.jsx';
import Icon from '../ui/Icon.jsx';
import './PriceSuggestion.css';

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

const millions = (v) => (v / 1e6).toLocaleString('vi-VN', { minimumFractionDigits: 1, maximumFractionDigits: 1 });
const range = (low, high) => (low >= 1e6
  ? `khoảng ${millions(low)} – ${millions(high)} triệu`
  : `khoảng ${money(low)} – ${money(high)}`);

function Box({ children, action }) {
  return (
    <section className="ui-price-hint" aria-live="polite">
      <div className="ui-price-hint__head">
        <h3 className="ui-price-hint__title"><Icon name="sparkles" size="sm" />Giá gợi ý từ AI</h3>
        {action}
      </div>
      {children}
    </section>
  );
}

/** Gợi ý giá rao bán cho bài đang soạn. Không tự điền: người bán quyết định. */
export default function PriceSuggestion({ listing, onUse }) {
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

  if (!ready) {
    return (
      <Alert tone="ai" title="Chưa thể gợi ý giá" className="ui-price-hint__alert">
        Chọn Danh mục và nhập Tiêu đề để AI gợi ý giá tham khảo.
      </Alert>
    );
  }

  const data = current?.data;
  if (data?.available && data.enough) {
    return (
      <Box action={<Button variant="ai" size="sm" onClick={() => onUse(data.price)}>Áp dụng</Button>}>
        <p>
          <span className="ui-price-hint__price">{money(data.price)}</span>
          <span className="ui-price-hint__note">{range(data.low, data.high)}</span>
        </p>
        <p className="ui-price-hint__note">
          Ước lượng từ giá rao bán của {data.trainedRows.toLocaleString('vi-VN')} tin công khai, không phải giá đã giao dịch.
          Trên dữ liệu kiểm tra, một nửa số tin lệch không quá {Math.round(data.medianError * 100)}%;
          khoảng trên chứa đúng giá khoảng {Math.round(data.rangeCoverage * 100)}% số tin.
          {data.similarCount > 0 && ` Có ${data.similarCount} tin cùng dòng máy.`}
        </p>
        {data.missingSpecs.length > 0 && (
          <p className="ui-price-hint__note">Nhập thêm {data.missingSpecs.map((m) => MISSING[m]).join(', ')} để sát hơn.</p>
        )}
        {data.warnings.map((w) => <p key={w} className="ui-price-hint__note ui-price-hint__note--warning">{WARNINGS[w]}</p>)}
      </Box>
    );
  }

  // TODO(design): the design shows only the answered box; the question is asked with this button.
  return (
    <Box
      action={(
        <Button variant="ai" size="sm" onClick={ask} disabled={!!current?.loading}>
          {current?.loading ? 'Đang ước lượng…' : 'Gợi ý giá'}
        </Button>
      )}
    >
      {!data && !current?.error && <p className="ui-price-hint__note">Giá tham khảo dựa trên các bài tương tự.</p>}
      {current?.error && <p className="ui-price-hint__note ui-price-hint__note--warning" role="alert">{current.error}</p>}
      {data && !data.available && <p className="ui-price-hint__note">Chưa có gợi ý giá cho danh mục này.</p>}
      {data?.available && !data.enough && (
        <p className="ui-price-hint__note">
          Chưa đủ thông tin để ước lượng. Hãy ghi rõ dòng máy trong tiêu đề
          {data.unknownBrand ? ', chọn thương hiệu' : ''}
          {data.missingSpecs.length > 0 ? ` hoặc nhập ${data.missingSpecs.map((m) => MISSING[m]).join(', ')}` : ''}.
        </p>
      )}
    </Box>
  );
}
