import { useCallback, useEffect, useRef, useState } from 'react';
import { streamChat } from '../api/ai.js';
import { api } from '../api/client.js';
import AiProductCard from '../components/AiProductCard.jsx';
import { NavPage } from '../components/MainNav.jsx';
import { useAuth } from '../context/AuthContext.jsx';
import { CONNECTIVITY, money } from '../utils.js';

const SESSION_ID_WORDS = 4;
const LABELS = {
  category: 'Danh mục', brand: 'Thương hiệu', price: 'Giá', ramGb: 'RAM',
  storageGb: 'Bộ nhớ', batteryHealth: 'Sức khỏe pin', screenInch: 'Màn hình',
  connectivity: 'Kết nối', noiseCancelling: 'Chống ồn', color: 'Màu',
};
const CATEGORIES = { 'dien-thoai': 'Điện thoại', laptop: 'Máy tính xách tay', 'tai-nghe': 'Tai nghe', 'ngoai-pham-vi': 'Ngoài ba ngành hàng của sàn' };
const OPERATORS = { eq: '=', gte: '≥', lte: '≤' };
const UNITS = { ramGb: ' GB', storageGb: ' GB', batteryHealth: '%', screenInch: ' inch' };
const STATES = { SATISFIED: '✓ Đã xác minh', UNKNOWN: '? Chưa xác định', VIOLATED: '✕ Vi phạm' };
const CHANNELS = { bm25: 'Từ khoá', text: 'Ngữ nghĩa', image: 'Hình ảnh' };
const SOURCE_LABELS = {
  ...LABELS, title: 'Tiêu đề', description: 'Mô tả', categorySlug: 'Danh mục',
  model: 'Mẫu sản phẩm', condition: 'Tình trạng', conditionPercent: 'Mức độ còn mới', location: 'Địa điểm',
};
const HISTORY_URL = '/ai/conversations';
const HISTORY_RETRY_MS = 300;
const HISTORY_ATTEMPTS = 4;
const MAX_MESSAGE_LENGTH = 4000;

function newSessionId() {
  return crypto.getRandomValues(new Uint32Array(SESSION_ID_WORDS)).join('-');
}

function displayValue(name, value) {
  if (value == null) return 'Chưa xác định';
  if (name === 'category') return CATEGORIES[value] ?? value;
  if (name === 'connectivity') return CONNECTIVITY[value] ?? value;
  if (name === 'noiseCancelling') {
    if (value === true || value === 'true') return 'Có';
    if (value === false || value === 'false') return 'Không';
  }
  if (name === 'price') return money(value);
  return UNITS[name] ? Number(value).toLocaleString('vi-VN') + UNITS[name] : value;
}

function displayRequired({ name, required }) {
  const [operator, ...value] = required.split(' ');
  const symbol = { '>=': '≥', '<=': '≤' }[operator] ?? operator;
  return `${symbol} ${displayValue(name, value.join(' '))}`;
}

function imageUrl(value) {
  if (typeof value !== 'string' || !value.trim()) return null;
  try {
    const url = new URL(value, window.location.href);
    return ['http:', 'https:'].includes(url.protocol) && !url.username && !url.password ? url.href : null;
  } catch {
    return null;
  }
}

function sourceLabel(field) {
  return SOURCE_LABELS[field?.replace(/^specs\./, '')] ?? field;
}

// The listing field a constraint is checked against, as the evidence entries name it.
function checkedField({ name }) {
  if (name === 'category') return 'categorySlug';
  return name === 'brand' || name === 'price' ? name : `specs.${name}`;
}

function ResultCard({ result, evidence }) {
  const { post, postId, checks = [], warnings = [] } = result;
  const citedUrl = imageUrl(result.citedImage?.url);
  // The summary only carries the first few images. Require an exact match in those images or the cover thumbnail.
  const ownImages = [post.thumbnailUrl, ...(post.images ?? []).flatMap((image) => [image.url, image.thumbnailUrl])];
  const citedImage = citedUrl && ownImages.some((url) => imageUrl(url) === citedUrl);
  const channels = Object.entries(CHANNELS).filter(([key]) => Number.isInteger(result.channels?.[key]));
  const messages = warnings.map((warning) => warning.message).filter(Boolean);
  // Fields already shown by a constraint check are not repeated.
  const otherEvidence = evidence.filter(({ field }) => !checks.some((check) => checkedField(check) === field));
  return (
    <AiProductCard post={post}>
      {STATES[result.state] && <div><span className="tag ai-tag">{STATES[result.state]}</span></div>}
      {messages.length > 0 && (
        <div className="ai-card-warning">
          <strong>⚠ Thông số nghi vấn</strong>
          <ul>{messages.map((message, index) => <li key={index}>{message}</li>)}</ul>
        </div>
      )}
      <details className="ai-evidence">
        <summary>Bằng chứng đối chiếu</summary>
        {checks.length ? (
          <ul>
            {checks.map((check, index) => (
              <li key={index}>
                <strong>{LABELS[check.name] ?? check.name}</strong> · {STATES[check.state]}
                <div>Yêu cầu {displayRequired(check)}</div>
                <div>Giá trị ghi nhận: {displayValue(check.name, check.observed)}</div>
                <div>Bài đăng #{postId} · {check.source ? `Trường dữ liệu: ${sourceLabel(check.source)}` : 'Chưa có trường dữ liệu đối chiếu'}</div>
              </li>
            ))}
          </ul>
        ) : <p>Không có ràng buộc cần đối chiếu.</p>}
        {otherEvidence.length > 0 && (
          <ul>
            {otherEvidence.map(({ field, value }, index) => (
              <li key={index}>Bài đăng #{postId} · Trường dữ liệu: {sourceLabel(field)} · {String(displayValue(
                field === 'categorySlug' ? 'category' : field?.replace(/^specs\./, ''), value))}</li>
            ))}
          </ul>
        )}
        {channels.length > 0 && (
          <p>Kênh tìm thấy bài đăng: {channels.map(([key, label]) => `${label} (hạng ${result.channels[key]})`).join(', ')}</p>
        )}
        {citedImage && (
          <figure className="ai-cited-image">
            <img src={citedUrl} alt="" loading="lazy" referrerPolicy="no-referrer" />
            <figcaption>Ảnh khớp nhất với câu hỏi — không dùng để xác minh thông số</figcaption>
          </figure>
        )}
      </details>
    </AiProductCard>
  );
}

const WARNING_TEXTS = new Map([
  ['llm_timeout', 'Mô hình tạo câu trả lời đã quá thời gian chờ.'],
  ['llm_quota', 'Nhà cung cấp mô hình đã giới hạn lượt gọi hoặc hết hạn mức.'],
  ['llm_provider_error', 'Mô hình tạo câu trả lời gặp lỗi.'],
  ['llm_invalid_answer', 'Câu trả lời từ mô hình không vượt qua bước kiểm tra.'],
  ['llm_daily_limit', 'Dịch vụ AI đã đạt giới hạn lượt gọi mô hình trong ngày.'],
]);

function Turn({ turn }) {
  const warnings = new Set(turn.done?.warnings?.map((warning) =>
    WARNING_TEXTS.get(warning) ?? 'Dịch vụ AI đã báo cảnh báo khi xử lý lượt này.'));
  if (turn.done?.mode === 'template') warnings.add('Dịch vụ đã dùng chế độ trả lời theo mẫu.');
  if (turn.done && !turn.answer?.trim()) {
    warnings.add('Câu trả lời có thể bị giữ lại nếu có kết quả nằm ngoài quyền xem của bạn.');
  }
  return (
    <article className="card stack ai-turn">
      <h2 className="ai-message">Bạn: {turn.message}</h2>
      {turn.constraints && (
        <div>
          <h3>Ràng buộc đã hiểu</h3>
          {turn.constraints.length ? (
            <ul className="row ai-chips">
              {turn.constraints.map(({ name, operator, value }) => (
                <li key={`${name}:${operator}`} className="tag ai-tag">
                  {LABELS[name] ?? name} {OPERATORS[operator]} {displayValue(name, value)}
                </li>
              ))}
            </ul>
          ) : <p>Chưa nhận diện ràng buộc nào.</p>}
        </div>
      )}
      {turn.answer && <p className="ai-message">{turn.answer}</p>}
      {turn.error && <p role="alert">{turn.error}</p>}
      {warnings.size > 0 && <ul className="ai-warnings">{[...warnings].map((warning) => <li key={warning}>{warning}</li>)}</ul>}
      {turn.results && (
        turn.results.length ? (
          <div className="ai-products">
            {turn.results.map((result) => <ResultCard key={result.postId} result={result}
              evidence={(turn.evidence ?? []).filter(({ postId }) => postId === result.postId)} />)}
          </div>
        ) : <p>Không có bài đăng để hiển thị.</p>
      )}
    </article>
  );
}

export default function AiAssistant() {
  const { user } = useAuth();
  return <AssistantSession key={user.id} storageKey={`techmarket.ai.lastSession.${user.id}`} />;
}

function conversationUrl(sessionId) {
  return `${HISTORY_URL}/${encodeURIComponent(sessionId)}`;
}

function pauseForHistory() {
  return new Promise((resolve) => setTimeout(resolve, HISTORY_RETRY_MS));
}

function AssistantSession({ storageKey }) {
  const [sessionId, setSessionId] = useState(newSessionId);
  const [message, setMessage] = useState('');
  const [turns, setTurns] = useState([]);
  const [busy, setBusy] = useState(false);
  const [opening, setOpening] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [history, setHistory] = useState(null);
  const [page, setPage] = useState(0);
  const [revision, setRevision] = useState(0);
  const [historyError, setHistoryError] = useState('');
  const request = useRef(null);
  const detailRequest = useRef(null);
  const input = useRef(null);

  const open = useCallback(async (id, restoring = false) => {
    detailRequest.current?.abort();
    const controller = new AbortController();
    detailRequest.current = controller;
    setOpening(true);
    setHistoryError('');
    try {
      for (let attempt = 1; attempt <= HISTORY_ATTEMPTS && !controller.signal.aborted; attempt++) {
        try {
          const detail = await api.get(conversationUrl(id));
          if (controller.signal.aborted) return;
          setSessionId(id);
          setTurns(detail.turns);
          setMessage('');
          localStorage.setItem(storageKey, id);
          return;
        } catch (error) {
          if (!restoring || error.status !== 404 || attempt === HISTORY_ATTEMPTS) throw error;
          // A reload can arrive before the completed turn has been written in the background.
          await pauseForHistory();
        }
      }
    } catch (error) {
      if (controller.signal.aborted) return;
      if (error.status === 404 && restoring) localStorage.removeItem(storageKey);
      else setHistoryError('Không thể mở cuộc trò chuyện.');
    } finally {
      if (!controller.signal.aborted) {
        detailRequest.current = null;
        setOpening(false);
        if (!restoring) input.current?.focus();
      }
    }
  }, [storageKey]);

  useEffect(() => {
    const last = localStorage.getItem(storageKey);
    if (last) void open(last, true);
    return () => {
      request.current?.abort();
      detailRequest.current?.abort();
    };
  }, [open, storageKey]);

  useEffect(() => {
    let active = true;
    api.get(HISTORY_URL, { page }).then((data) => {
      if (active) {
        setHistory(data);
        if (data.items.length === 0 && page > 0) setPage(page - 1);
      }
    }).catch(() => {
      if (active) setHistoryError('Không thể tải lịch sử trò chuyện.');
    });
    return () => { active = false; };
  }, [page, revision]);

  const reset = () => {
    detailRequest.current?.abort();
    detailRequest.current = null;
    setOpening(false);
    setSessionId(newSessionId());
    setMessage('');
    setTurns([]);
    localStorage.removeItem(storageKey);
    input.current?.focus();
  };

  const remove = async (id) => {
    setDeleting(true);
    setHistoryError('');
    try {
      await api.del(conversationUrl(id));
      if (sessionId === id) reset();
      setRevision((old) => old + 1);
      input.current?.focus();
    } catch {
      setHistoryError('Không thể xoá cuộc trò chuyện.');
    } finally {
      setDeleting(false);
    }
  };

  const send = async (e) => {
    e.preventDefault();
    const text = message.trim();
    if (!text || request.current || opening || deleting) return;
    const controller = new AbortController();
    request.current = controller;
    setMessage('');
    setTurns((old) => [...old, { message: text, answer: '' }]);
    setBusy(true);

    const updateTurn = (patch) => {
      if (!controller.signal.aborted) {
        setTurns((old) => [...old.slice(0, -1), { ...old.at(-1), ...patch(old.at(-1)) }]);
      }
    };
    try {
      await streamChat({ sessionId, message: text }, controller.signal, (event, data) => {
        switch (event) {
          case 'constraints': updateTurn(() => ({ constraints: data })); break;
          case 'results': updateTurn(() => ({ results: data })); break;
          case 'token': updateTurn((turn) => ({ answer: turn.answer + data.text })); break;
          case 'evidence': updateTurn(() => ({ evidence: data })); break;
          case 'done': updateTurn(() => ({ done: data })); break;
        }
      });
      if (!controller.signal.aborted) {
        localStorage.setItem(storageKey, sessionId);
        setPage(0);
        setRevision((old) => old + 1);
        void pauseForHistory().then(() => {
          if (!controller.signal.aborted) setRevision((old) => old + 1);
        });
      }
    } catch (error) {
      updateTurn(() => ({ error: error.code === 'AI_UNAVAILABLE'
        ? 'Trợ lý mua sắm tạm thời không khả dụng. Vui lòng thử lại sau.'
        : 'Không thể nhận đầy đủ câu trả lời. Vui lòng thử lại.' }));
    } finally {
      if (request.current === controller && !controller.signal.aborted) {
        request.current = null;
        setBusy(false);
      }
    }
  };

  return (
    <NavPage>
      <div className="stack">
        <div className="row between ai-heading">
          <h1>Trợ lý mua sắm</h1>
          <button type="button" className="secondary" disabled={busy || deleting} onClick={reset}>Cuộc trò chuyện mới</button>
        </div>
        <details className="card ai-history" open>
          <summary>Lịch sử trò chuyện</summary>
          {historyError && <p role="alert">{historyError}</p>}
          {history?.items.length === 0 && <p>Chưa có cuộc trò chuyện nào.</p>}
          {history?.items.length > 0 && (
            <ul>
              {history.items.map(({ sessionId: id, title }) => (
                <li key={id}>
                  <button type="button" className="secondary ai-history-title" aria-current={id === sessionId ? 'true' : undefined}
                    disabled={busy || deleting} onClick={() => open(id)}>{title || 'Cuộc trò chuyện'}</button>
                  <button type="button" className="secondary" aria-label={`Xoá cuộc trò chuyện ${title}`}
                    disabled={busy || opening || deleting} onClick={() => remove(id)}>Xoá</button>
                </li>
              ))}
            </ul>
          )}
          {history?.totalPages > 1 && (
            <div className="row">
              <button type="button" className="secondary" disabled={page === 0}
                onClick={() => setPage(page - 1)}>Mới hơn</button>
              <button type="button" className="secondary" disabled={page >= history.totalPages - 1}
                onClick={() => setPage(page + 1)}>Cũ hơn</button>
            </div>
          )}
        </details>
        {opening && <p role="status">Đang mở cuộc trò chuyện…</p>}
        {turns.map((turn, index) => <Turn key={index} turn={turn} />)}
        <form className="card" onSubmit={send}>
          <label htmlFor="ai-message">Bạn muốn tìm sản phẩm gì?</label>
          <div className="ai-compose">
            <input id="ai-message" ref={input} value={message} onChange={(e) => setMessage(e.target.value)}
              placeholder="Ví dụ: Laptop RAM 16 GB dưới 15 triệu" maxLength={MAX_MESSAGE_LENGTH} required />
            <button aria-disabled={busy || opening || deleting}>{busy ? 'Đang gửi…' : 'Gửi'}</button>
          </div>
          <div role="status" className="small">{busy ? 'Trợ lý đang xử lý yêu cầu…'
            : turns.at(-1)?.done ? 'Trợ lý đã xử lý xong yêu cầu.' : ''}</div>
        </form>
      </div>
    </NavPage>
  );
}
