import { Link, Outlet, useLocation } from 'react-router-dom';
import { api } from '../../api/client.js';
import { BRAND } from '../../brand.js';
import { CONDITIONS, money, timeShort } from '../../utils.js';
import { useLoad } from '../common.jsx';
import ProductCard from '../post/ProductCard.jsx';
import Button from '../ui/Button.jsx';
import Icon from '../ui/Icon.jsx';
import './AuthLayout.css';

const TO_LOGIN = { question: 'Nhớ mật khẩu rồi?', to: '/login', action: 'Đăng nhập' };

/** Hero headline and top-right prompt of each auth screen (flow 01). */
const SCREENS = {
  '/register': {
    title: ['Tham gia cộng đồng', 'đồ công nghệ cũ.'],
    prompt: { question: 'Đã có tài khoản?', to: '/login', action: 'Đăng nhập' },
  },
  '/login': {
    title: ['Mua bán đồ công nghệ cũ,', 'như lướt bảng tin.'],
    prompt: { question: 'Chưa có tài khoản?', to: '/register', action: 'Đăng ký' },
  },
  // TODO(backend): the design offers "Liên hệ" support here; there is no support channel, so it is hidden.
  '/verify': { title: ['Một bước nữa', 'là xong!'] },
  '/forgot-password': { title: ['Lấy lại quyền', 'truy cập tài khoản.'], prompt: TO_LOGIN },
  '/reset-password': { title: ['Gần xong rồi,', 'chọn mật khẩu mới.'], prompt: TO_LOGIN },
};

const FEATURE_LINES = [
  { icon: 'users', text: 'Bảng tin từ người bạn theo dõi & nhóm đã tham gia' },
  { icon: 'sparkles', text: 'AI gợi ý giá khi đăng bán, chatbot tư vấn khi mua' },
  { icon: 'shield', text: 'Đánh giá sao, chặn & báo cáo để giao dịch an toàn' },
];

/** The two newest public posts as example cards; the block is hidden when there are none (Q13). */
function HeroProducts() {
  // Anonymous: a stored token that can no longer be refreshed must not end a "session" from the login screen.
  const feed = useLoad(() => api.get('/feed', { size: 2 }, { anonymous: true }).catch(() => null), []);
  const items = feed.data?.items?.slice(0, 2);
  if (!items?.length) return null;
  return (
    <div className="ui-auth__products">
      {items.map((p) => (
        <ProductCard
          key={p.share ? `s${p.share.id}` : `p${p.id}`}
          to={`/posts/${p.id}`}
          image={p.thumbnailUrl}
          badge={CONDITIONS[p.condition]}
          price={money(p.price)}
          title={p.title}
          meta={[p.location, timeShort(p.createdAt)].filter(Boolean).join(' · ')}
        />
      ))}
    </div>
  );
}

/** Full page frame of the auth screens: no app header, hero block on the left, form card on the right. */
export default function AuthLayout() {
  const { pathname } = useLocation();
  const screen = SCREENS[pathname] || SCREENS['/login'];
  return (
    <div className="ui-auth">
      <header className="ui-auth__top">
        <Link to="/" className="ui-auth__brand">
          <span className="ui-auth__logo">{BRAND.short}</span>
          <span className="ui-auth__name">{BRAND.name}</span>
        </Link>
        {screen.prompt && (
          <div className="ui-auth__prompt">
            <span>{screen.prompt.question}</span>
            <Button as={Link} to={screen.prompt.to} variant="secondary" size="sm">{screen.prompt.action}</Button>
          </div>
        )}
      </header>
      <div className="ui-auth__body">
        <section className="ui-auth__hero">
          <p className="ui-auth__eyebrow"><Icon name="sparkles" size="sm" />Mạng xã hội mua bán đồ công nghệ cũ</p>
          <h2 className="ui-auth__title">{screen.title[0]}<br />{screen.title[1]}</h2>
          <p className="ui-auth__lead">
            Theo dõi người bán uy tín, tham gia nhóm cùng sở thích, hỏi AI để chọn máy đúng nhu cầu và giá hợp lý.
          </p>
          <HeroProducts />
          <ul className="ui-auth__features">
            {FEATURE_LINES.map((f) => (
              <li key={f.icon}>
                <span className="ui-auth__feature-icon"><Icon name={f.icon} size="sm" /></span>
                {f.text}
              </li>
            ))}
          </ul>
        </section>
        <div className="ui-auth__card"><Outlet /></div>
      </div>
    </div>
  );
}
