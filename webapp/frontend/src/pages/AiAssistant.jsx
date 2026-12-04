import { useCallback, useEffect, useRef, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { streamChat } from '../api/ai.js';
import { api } from '../api/client.js';
import AiProductCard from '../components/AiProductCard.jsx';
import MessageBubble from '../components/social/MessageBubble.jsx';
import Alert from '../components/ui/Alert.jsx';
import Button from '../components/ui/Button.jsx';
import EmptyState from '../components/ui/EmptyState.jsx';
import Icon from '../components/ui/Icon.jsx';
import FilePicker, { isAcceptedImage } from '../components/ui/FilePicker.jsx';
import IconButton from '../components/ui/IconButton.jsx';
import PopoverMenu from '../components/ui/PopoverMenu.jsx';
import StatusBadge from '../components/ui/StatusBadge.jsx';
import { BRAND } from '../brand.js';
import { useAuth } from '../context/AuthContext.jsx';
import { CONNECTIVITY, money } from '../utils.js';
import './AiAssistant.css';

const SESSION_ID_WORDS = 4;
const LABELS = {
  category: 'Danh mục', brand: 'Thương hiệu', price: 'Giá', ramGb: 'RAM',
  storageGb: 'Bộ nhớ', batteryHealth: 'Sức khỏe pin', screenInch: 'Màn hình',
  connectivity: 'Kết nối', noiseCancelling: 'Chống ồn', color: 'Màu', chipTier: 'Bậc chip (1-5)',
  // specs read from the catalogue of models (ai-service config/catalog)
  panelType: "Loại màn hình",
  refreshHz: "Tần số quét (Hz)",
  peakBrightnessNits: "Độ sáng tối đa (nit)",
  batteryMah: "Dung lượng pin (mAh)",
  wiredChargeW: "Công suất sạc (W)",
  wirelessCharging: "Sạc không dây",
  mainCameraMp: "Camera chính (MP)",
  ois: "Chống rung quang học",
  telephotoZoomX: "Zoom quang học (lần)",
  ultrawide: "Camera góc siêu rộng",
  selfieMp: "Camera selfie (MP)",
  stereoSpeakers: "Loa stereo",
  headphoneJack: "Giắc tai nghe 3,5 mm",
  waterproofLevel: "Cấp chống nước (IPx)",
  fiveG: "Hỗ trợ 5G",
  nfc: "NFC",
  microSd: "Khe thẻ nhớ",
  weightG: "Cân nặng (g)",
  releaseYear: "Năm ra mắt",
  securityUpdateYears: "Năm cập nhật bảo mật",
  gpuDiscrete: "Card đồ họa rời",
  gpuVramGb: "VRAM card đồ họa (GB)",
  srgbPercent: "Độ phủ sRGB (%)",
  weightKg: "Cân nặng (kg)",
  batteryWh: "Dung lượng pin (Wh)",
  touchscreen: "Màn hình cảm ứng",
  convertible: "Xoay gập 2 trong 1",
  hdmi: "Cổng HDMI",
  thunderbolt: "Cổng Thunderbolt",
  usbC: "Cổng USB-C",
  sdCardSlot: "Khe thẻ SD",
  ethernet: "Cổng mạng",
  backlitKeyboard: "Bàn phím có đèn nền",
  numpad: "Bàn phím số",
  upgradableRam: "RAM nâng cấp được",
  upgradableSsd: "SSD nâng cấp được",
  webcamP: "Độ phân giải webcam (p)",
  fingerprint: "Cảm biến vân tay",
  fanless: "Không quạt",
  militaryGrade: "Chuẩn bền quân sự",
  thicknessMm: "Độ dày (mm)",
  headphoneType: "Kiểu đeo",
  transparencyMode: "Chế độ xuyên âm",
  hiResCodec: "Âm thanh chất lượng cao",
  bluetoothVersion: "Phiên bản Bluetooth",
  lowLatencyMode: "Chế độ độ trễ thấp",
  micCount: "Số mic",
  batteryHours: "Giờ nghe mỗi lần sạc",
  fastCharge: "Sạc nhanh",
  multipoint: "Kết nối nhiều thiết bị",
  wirelessChargingCase: "Hộp sạc không dây",
  spatialAudio: "Âm thanh không gian",
  foldable: "Gập gọn",
};
const CATEGORIES = { 'dien-thoai': 'Điện thoại', laptop: 'Máy tính xách tay', 'tai-nghe': 'Tai nghe', 'ngoai-pham-vi': 'Ngoài ba ngành hàng của sàn' };
const OPERATORS = { eq: '=', ne: '≠', gte: '≥', lte: '≤' };
const UNITS = { ramGb: ' GB', storageGb: ' GB', batteryHealth: '%', screenInch: ' inch' };
const STATES = { SATISFIED: 'Đã xác minh', UNKNOWN: 'Chưa xác định', VIOLATED: 'Vi phạm' };
const STATE_TONES = { SATISFIED: 'success', UNKNOWN: 'warning', VIOLATED: 'danger' };
const CHANNELS = { bm25: 'Từ khoá', text: 'Ngữ nghĩa', image: 'Hình ảnh', photo: 'Ảnh bạn gửi' };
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
  const symbol = { '>=': '≥', '<=': '≤', '!=': '≠' }[operator] ?? operator;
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
      {STATES[result.state] && <StatusBadge tone={STATE_TONES[result.state]}>{STATES[result.state]}</StatusBadge>}
      {messages.length > 0 && (
        <div className="ui-ai__suspect">
          <strong><Icon name="alert-triangle" size="sm" />Thông số nghi vấn</strong>
          <ul>{messages.map((message, index) => <li key={index}>{message}</li>)}</ul>
        </div>
      )}
      <details className="ui-ai__evidence">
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
          <figure className="ui-ai__cited">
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
  ['image_unavailable', 'Không dùng được ảnh bạn gửi nên kết quả chỉ dựa trên chữ.'],
]);

function Turn({ turn, onRetry }) {
  const warnings = new Set(turn.done?.warnings?.map((warning) =>
    WARNING_TEXTS.get(warning) ?? 'Dịch vụ AI đã báo cảnh báo khi xử lý lượt này.'));
  if (turn.done?.mode === 'template') warnings.add('Dịch vụ đã dùng chế độ trả lời theo mẫu.');
  // Answered from a guide document or a greeting: there are no constraints or listings to show.
  const guide = turn.done?.mode?.startsWith('knowledge') || turn.done?.mode === 'greeting';
  if (turn.done && !turn.answer?.trim()) {
    warnings.add('Câu trả lời có thể bị giữ lại nếu có kết quả nằm ngoài quyền xem của bạn.');
  }
  const answered = turn.constraints || turn.answer || turn.results || warnings.size > 0;
  const retry = onRetry && (
    <Button variant="secondary" icon="refresh" block onClick={onRetry}>Thử lại</Button>
  );
  return (
    <article className="ui-ai__turn">
      <MessageBubble mine className="ui-ai__question">
        <span className="ui-sr-only">Bạn: </span>
        {turn.photoUrl && <img className="ui-ai__photo" src={turn.photoUrl} alt="Ảnh bạn gửi để tìm" />}
        {turn.message}
      </MessageBubble>

      {(answered || !turn.error) && (
        <div className="ui-ai__reply">
          <span className="ui-ai__avatar" aria-hidden="true"><Icon name="sparkles" size="sm" /></span>
          <div className="ui-ai__answer">
            {!answered && <p className="ui-note">Trợ lý đang xử lý yêu cầu…</p>}
            {turn.constraints && !guide && (
              <div className="ui-ai__constraints">
                <h3>Ràng buộc đã hiểu</h3>
                {turn.constraints.length ? (
                  <ul>
                    {turn.constraints.map(({ name, operator, value, needName }) => (
                      <li key={`${name}:${operator}:${value}`} title={needName ? `Từ nhu cầu: ${needName}` : undefined}>
                        <StatusBadge tone="ai">{LABELS[name] ?? name} {OPERATORS[operator]} {displayValue(name, value)}</StatusBadge>
                      </li>
                    ))}
                  </ul>
                ) : <p className="ui-note">Chưa nhận diện ràng buộc nào.</p>}
              </div>
            )}
            {turn.answer && <p className="ui-ai__text">{turn.answer}</p>}
            {warnings.size > 0 && (
              <ul className="ui-ai__warnings">{[...warnings].map((warning) => <li key={warning}>{warning}</li>)}</ul>
            )}
            {turn.results && !guide && (
              turn.results.length ? (
                <div>
                  <h3 className="ui-ai__sources-title">Nguồn tham khảo</h3>
                  <div className="ui-ai__sources">
                    {turn.results.map((result) => <ResultCard key={result.postId} result={result}
                      evidence={(turn.evidence ?? []).filter(({ postId }) => postId === result.postId)} />)}
                  </div>
                </div>
              ) : <p className="ui-note">Không có bài đăng để hiển thị.</p>
            )}
          </div>
        </div>
      )}
      {/* TODO(backend): the answer carries no follow-up suggestions, so the chips of the design are hidden. */}

      {turn.error && (turn.limited ? (
        // TODO(backend): there is only the per-minute rate limit, no daily allowance for guests.
        <div className="ui-ai__failure">
          <Alert tone="ai" title="Bạn đang hỏi quá nhanh">{turn.error}</Alert>
          {retry}
        </div>
      ) : (
        <div className="ui-ai__failure">
          <Alert tone="danger" title="Không thể trả lời lúc này">{turn.error}</Alert>
          {retry}
        </div>
      ))}
    </article>
  );
}

export default function AiAssistant() {
  const { user } = useAuth();
  return <AssistantSession key={user.id} storageKey={`techmarket.ai.lastSession.${user.id}`} />;
}

/** One entry of the history, with its menu. */
function HistoryItem({ title, current, disabled, deleteDisabled, onOpen, onDelete }) {
  const label = `Tuỳ chọn cuộc trò chuyện ${title}`;
  return (
    <li className={`ui-ai__item${current ? ' ui-ai__item--current' : ''}`}>
      <button type="button" className="ui-ai__open" aria-current={current ? 'true' : undefined} disabled={disabled}
        onClick={onOpen} title={title}>
        <Icon name="message-square" size="sm" />
        <span>{title}</span>
      </button>
      {/* TODO(design): the design has no way to delete a conversation. */}
      <PopoverMenu
        label={label}
        items={[{ id: 'delete', label: 'Xoá', icon: 'trash', danger: true, disabled: deleteDisabled, onSelect: onDelete }]}
        trigger={(props) => (
          <button type="button" className="ui-ai__more" aria-label={label} title="Tuỳ chọn" {...props}>
            <Icon name="more-horizontal" size="sm" />
          </button>
        )}
      />
    </li>
  );
}

function conversationUrl(sessionId) {
  return `${HISTORY_URL}/${encodeURIComponent(sessionId)}`;
}

function pauseForHistory() {
  return new Promise((resolve) => setTimeout(resolve, HISTORY_RETRY_MS));
}

function AssistantSession({ storageKey }) {
  const [params] = useSearchParams();
  // "Hỏi AI" of the marketplace brings its question: it is filled in, not sent, in a new conversation.
  const [asked] = useState(() => (params.get('q') || '').slice(0, MAX_MESSAGE_LENGTH));
  const [sessionId, setSessionId] = useState(newSessionId);
  const [message, setMessage] = useState(asked);
  const [turns, setTurns] = useState([]);
  const [busy, setBusy] = useState(false);
  // The picture chosen to search by: { file, url } with a preview url, until the question is sent.
  const [photo, setPhoto] = useState(null);
  const [photoError, setPhotoError] = useState('');
  const [opening, setOpening] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [history, setHistory] = useState(null);
  const [page, setPage] = useState(0);
  const [revision, setRevision] = useState(0);
  const [historyError, setHistoryError] = useState('');
  const request = useRef(null);
  const detailRequest = useRef(null);
  const input = useRef(null);
  const scroller = useRef(null);
  // Preview urls of pictures sent in this conversation, released when it is left.
  const photoUrls = useRef(new Set());
  // Follow the answer while it streams, unless the reader scrolled up.
  const follow = useRef(true);

  useEffect(() => {
    if (follow.current && scroller.current) scroller.current.scrollTop = scroller.current.scrollHeight;
  }, [turns]);

  const previewUrl = (file) => {
    const url = URL.createObjectURL(file);
    photoUrls.current.add(url);
    return url;
  };
  const forgetPhotos = () => {
    photoUrls.current.forEach((url) => URL.revokeObjectURL(url));
    photoUrls.current.clear();
  };
  useEffect(() => forgetPhotos, []);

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
          forgetPhotos();
          setPhoto(null);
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
    if (last && !asked) void open(last, true);
    return () => {
      request.current?.abort();
      detailRequest.current?.abort();
    };
  }, [open, storageKey, asked]);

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
    forgetPhotos();
    setPhoto(null);
    setPhotoError('');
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

  const submit = (e) => {
    e.preventDefault();
    void send(message.trim(), false, photo);
  };

  const choosePhoto = ([file]) => {
    if (!isAcceptedImage(file)) {
      setPhotoError('Chỉ nhận ảnh JPG, PNG hoặc WebP, tối đa 5 MB.');
      return;
    }
    setPhotoError('');
    setPhoto({ file, url: previewUrl(file) });
  };

  // `retry` replaces the failed last turn and leaves the draft alone. `picture` is { file, url } to search by.
  const send = async (text, retry = false, picture = null) => {
    if ((!text && !picture) || request.current || opening || deleting) return;
    const controller = new AbortController();
    request.current = controller;
    follow.current = true;
    if (!retry) {
      setMessage('');
      setPhoto(null);
    }
    setPhotoError('');
    setTurns((old) => [...(retry ? old.slice(0, -1) : old),
      { message: text, answer: '', photo: picture, photoUrl: picture?.url }]);
    setBusy(true);

    const updateTurn = (patch) => {
      if (!controller.signal.aborted) {
        setTurns((old) => [...old.slice(0, -1), { ...old.at(-1), ...patch(old.at(-1)) }]);
      }
    };
    try {
      await streamChat({ sessionId, message: text, image: picture?.file }, controller.signal, (event, data) => {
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
      const limited = error.status === 429;
      updateTurn(() => ({ limited, error: error.code === 'AI_UNAVAILABLE'
        ? 'Trợ lý mua sắm tạm thời không khả dụng. Vui lòng thử lại sau.'
        : limited ? error.message : 'Không thể nhận đầy đủ câu trả lời. Vui lòng thử lại.' }));
    } finally {
      if (request.current === controller && !controller.signal.aborted) {
        request.current = null;
        setBusy(false);
      }
    }
  };

  return (
    <div className="ui-ai">
      <aside className="ui-ai__history">
        <h2 className="ui-ai__history-title">Lịch sử hỏi đáp</h2>
        {historyError && <p className="ui-ai__history-error" role="alert">{historyError}</p>}
        {history?.items.length === 0 && <p className="ui-note">Chưa có cuộc trò chuyện nào.</p>}
        {history?.items.length > 0 && (
          <ul>
            {history.items.map(({ sessionId: id, title }) => (
              <HistoryItem key={id} title={title || 'Cuộc trò chuyện'} current={id === sessionId}
                disabled={busy || deleting} deleteDisabled={busy || opening || deleting}
                onOpen={() => { follow.current = true; open(id); }} onDelete={() => remove(id)} />
            ))}
          </ul>
        )}
        {history?.totalPages > 1 && (
          <div className="ui-pager">
            <Button variant="secondary" size="sm" disabled={page === 0} onClick={() => setPage(page - 1)}>Mới hơn</Button>
            <Button variant="secondary" size="sm" disabled={page >= history.totalPages - 1}
              onClick={() => setPage(page + 1)}>Cũ hơn</Button>
          </div>
        )}
      </aside>

      <section className="ui-ai__main">
        <header className="ui-ai__header">
          <span className="ui-ai__badge" aria-hidden="true"><Icon name="sparkles" size="md" /></span>
          <div className="ui-ai__heading">
            <h1>Trợ lý AI {BRAND.name}</h1>
            <p>Tư vấn từ bài đăng đang bán và tài liệu hướng dẫn</p>
          </div>
          <Button variant="secondary" size="sm" icon="plus" disabled={busy || deleting} onClick={reset}>
            Cuộc trò chuyện mới
          </Button>
        </header>

        <div
          className="ui-ai__scroll" ref={scroller}
          onScroll={(e) => {
            const el = e.currentTarget;
            follow.current = el.scrollHeight - el.scrollTop - el.clientHeight < 80;
          }}
        >
          {opening && <p className="ui-list-note" role="status">Đang mở cuộc trò chuyện…</p>}
          {/* TODO(design): the design has no empty conversation. */}
          {!opening && turns.length === 0 && (
            <EmptyState icon="sparkles" title="Bạn muốn tìm sản phẩm gì?" text="Ví dụ: Laptop RAM 16 GB dưới 15 triệu" />
          )}
          {turns.map((turn, index) => (
            <Turn key={index} turn={turn}
              onRetry={turn.error && index === turns.length - 1 && !busy ? () => send(turn.message, true, turn.photo) : undefined} />
          ))}
        </div>

        {photoError && <p className="ui-ai__attach-error" role="alert">{photoError}</p>}
        {photo && (
          <div className="ui-ai__attached">
            <img src={photo.url} alt="Ảnh sẽ dùng để tìm" />
            <span>Tìm sản phẩm giống ảnh này. Bạn có thể thêm chữ, ví dụ "dưới 8 triệu".</span>
            <IconButton icon="x" size="sm" label="Bỏ ảnh" onClick={() => setPhoto(null)} />
          </div>
        )}
        <form className="ui-ai__compose" onSubmit={submit}>
          <FilePicker onFiles={choosePhoto}>
            {(pick) => (
              <IconButton icon="image" variant="ghost" label="Đính kèm ảnh để tìm sản phẩm giống" onClick={pick}
                disabled={busy || opening || deleting} />
            )}
          </FilePicker>
          <input id="ai-message" ref={input} value={message} onChange={(e) => setMessage(e.target.value)}
            aria-label="Bạn muốn tìm sản phẩm gì?"
            placeholder={photo ? 'Thêm mô tả nếu muốn (không bắt buộc)…' : 'Hỏi về sản phẩm, mức giá, cách mua bán…'}
            maxLength={MAX_MESSAGE_LENGTH} required={!photo} autoComplete="off" />
          <IconButton type="submit" variant="ai" icon="send" label={busy ? 'Đang gửi…' : 'Gửi'}
            aria-disabled={busy || opening || deleting} />
        </form>
        <div role="status" className="ui-sr-only">{busy ? 'Trợ lý đang xử lý yêu cầu…'
          : turns.at(-1)?.done ? 'Trợ lý đã xử lý xong yêu cầu.' : ''}</div>
      </section>
    </div>
  );
}
