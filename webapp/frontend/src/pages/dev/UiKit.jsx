// Temporary development page (/__ui), only bundled in dev. Remove in WP17.
import { useState } from 'react';
import {
  Alert, Avatar, Button, Card, Checkbox, Chip, CountBadge, EmptyState, GroupAvatar, Icon, ICON_NAMES, IconButton,
  KeyValueList, OtpInput, PasswordRules, Radio, RadioCard, SearchInput, Select, SpecChip, StatusBadge, Tabs,
  TextArea, TextField, Toggle,
} from '../../components/ui/index.js';
import Overlays from './UiKitOverlays.jsx';
import UiKitCards from './UiKitCards.jsx';
import './UiKit.css';

const user = { fullName: 'T' };
const VARIANTS = ['primary', 'secondary', 'ai', 'soft', 'danger', 'ghost'];

function Section({ id, title, children }) {
  return (
    <section id={id} className="ui-kit__section">
      <h2>{title}</h2>
      {children}
    </section>
  );
}

export default function UiKit() {
  const [tab, setTab] = useState('posts');
  const [otp, setOtp] = useState('4829');
  const [chip, setChip] = useState('b');
  const [privacy, setPrivacy] = useState('PUBLIC');
  return (
    <div className="ui-kit">
      <Section id="kit-buttons" title="Button">
        <div className="ui-kit__row">
          {VARIANTS.map((v) => <Button key={v} variant={v}>Button</Button>)}
          {VARIANTS.map((v) => <Button key={v} variant={v} size="sm">Button</Button>)}
        </div>
        <div className="ui-kit__row">
          <Button variant="ai" icon="sparkles">Hỏi AI</Button>
          <Button disabled>Tạo tài khoản</Button>
          <Button variant="danger" disabled>Gửi báo cáo</Button>
          <Button variant="ghost-danger">Xoá đánh giá</Button>
          <Button variant="secondary" icon="home" as="a" href="#kit-buttons">Về Bảng tin</Button>
        </div>
        <div className="ui-kit__col"><Button block icon="send">Gửi mã mới</Button></div>
        <div className="ui-kit__row">
          <IconButton icon="message-square" label="Tin nhắn" badge={2} />
          <IconButton icon="bell" label="Thông báo" badge={5} />
          <IconButton icon="plus" label="Đăng bán" />
          <IconButton icon="sparkles" label="Trợ lý AI" variant="ai" />
          <IconButton icon="message-square" label="Đang chọn" active />
          <IconButton icon="x" label="Đóng" size="sm" />
          <IconButton icon="more-horizontal" label="Thêm" variant="ghost" size="sm" />
          <CountBadge count={14} variant="nav" />
        </div>
      </Section>

      <Section id="kit-chips" title="Chip / Badge">
        <div className="ui-kit__row">
          <Chip selected={chip === 'a'} onClick={() => setChip('a')}>Tất cả</Chip>
          <Chip selected={chip === 'b'} onClick={() => setChip('b')}>Tất cả</Chip>
          {['success', 'warning', 'danger', 'neutral', 'ai'].map((t) => <StatusBadge key={t} tone={t}>Đang bán</StatusBadge>)}
          <SpecChip icon="cpu">Apple M1</SpecChip>
          <SpecChip icon="database">8GB · 256GB</SpecChip>
          <SpecChip icon="map-pin">Cầu Giấy</SpecChip>
        </div>
      </Section>

      <Section id="kit-avatars" title="Avatar / Toggle / Checkbox / Radio">
        <div className="ui-kit__row">
          {[24, 32, 40, 56, 128].map((s) => <Avatar key={s} user={user} size={s} />)}
          <Avatar user={user} size={40} presence />
          <Avatar user={user} size={56} presence />
          <Avatar user={user} size={128} ring />
          <GroupAvatar group={{}} />
          <GroupAvatar group={{}} size={56} />
        </div>
        <div className="ui-kit__row">
          <Toggle defaultChecked aria-label="Bật" />
          <Toggle aria-label="Tắt" />
          <Checkbox defaultChecked aria-label="Đã chọn" />
          <Checkbox aria-label="Chưa chọn" />
          <Radio name="r" defaultChecked aria-label="Đã chọn" />
          <Radio name="r" aria-label="Chưa chọn" />
          <Checkbox defaultChecked>Tôi đồng ý với Điều khoản &amp; Quy tắc cộng đồng</Checkbox>
          <Checkbox disabled>Vô hiệu</Checkbox>
        </div>
        <div className="ui-kit__col ui-kit__col--wide">
          {[
            ['PUBLIC', 'globe', 'Công khai', 'Ai cũng xem được thành viên và bài đăng'],
            ['PRIVATE', 'lock', 'Riêng tư', 'Chỉ thành viên xem được bài; người ngoài thấy tên và mô tả'],
          ].map(([value, icon, title, description]) => (
            <RadioCard key={value} name="privacy" icon={icon} title={title} description={description}
              checked={privacy === value} onChange={() => setPrivacy(value)} />
          ))}
        </div>
      </Section>

      <Section id="kit-forms" title="Form">
        <div className="ui-kit__row ui-kit__row--top">
          <div className="ui-kit__col"><TextField label="Nhãn" placeholder="Nhập nội dung..." /></div>
          <div className="ui-kit__col"><TextField label="Nhãn" placeholder="Nhập nội dung..." id="kit-focus" /></div>
          <div className="ui-kit__col"><TextField label="Nhãn" placeholder="Nhập nội dung..." error="Vui lòng nhập họ tên." /></div>
        </div>
        <div className="ui-kit__row ui-kit__row--top">
          <div className="ui-kit__col">
            <TextField label="Họ và tên" icon="user" defaultValue="Nguyễn Minh Anh" />
            <TextField label="Email" readOnly defaultValue="minhanh@gmail.com" hint="Không thể đổi email." />
            <Select label="Danh mục" options={[{ value: '', label: 'Tất cả' }, { value: 'l', label: 'Laptop' }]} />
          </div>
          <div className="ui-kit__col">
            <TextArea label="Mô tả" defaultValue="Nơi mua bán, trao đổi laptop cũ khu vực Hà Nội." />
            <PasswordRules rules={[
              { label: 'Tối thiểu 8 ký tự', ok: true },
              { label: 'Có chữ hoa và chữ thường', ok: true },
              { label: 'Có ít nhất 1 chữ số', ok: false },
            ]} />
          </div>
          <div className="ui-kit__col">
            <SearchInput placeholder="Tìm trên TechMarket" />
            <p />
            <SearchInput size="sm" placeholder="Tìm đoạn chat" />
            <p />
            <OtpInput value={otp} onChange={setOtp} />
            <p />
            <OtpInput value="482917" onChange={() => {}} error />
          </div>
        </div>
      </Section>

      <Section id="kit-tabs" title="Tabs / Alert / Empty / Card">
        <Tabs label="Ví dụ" value={tab} onChange={setTab}
          items={[{ id: 'posts', label: 'Bài đăng' }, { id: 'ratings', label: 'Đánh giá', count: 23 }, { id: 'about', label: 'Giới thiệu' }]} />
        <div className="ui-kit__row ui-kit__row--top">
          <div className="ui-kit__col ui-kit__col--wide">
            <Alert tone="danger" title="Mã xác thực không đúng">Bạn còn 3 lần thử.</Alert>
            <Alert tone="warning" icon="clock" title="Mã đã hết hiệu lực">Mã quá 5 phút. Vui lòng yêu cầu mã mới.</Alert>
            <Alert tone="info" icon="star" title="Bạn đã đánh giá 4 sao">“Người bán nhiệt tình, máy đúng mô tả.”</Alert>
            <Alert tone="ai" title="Giá gợi ý từ AI">Chọn Danh mục, Model và Tình trạng.</Alert>
          </div>
          <Card variant="raised" className="ui-kit__col ui-kit__col--wide">
            <EmptyState icon="bookmark" title="Chưa có bài đã lưu" text="Bấm “Lưu” trên bài đăng để xem lại sau."
              actions={<Button icon="shopping-bag">Tới Chợ</Button>} />
            <EmptyState icon="user" tone="warning" title="Trang này không khả dụng"
              actions={<Button variant="secondary" icon="home">Về Bảng tin</Button>} />
          </Card>
          <Card variant="panel" className="ui-kit__col">
            <KeyValueList items={[
              { label: 'Danh mục', value: 'Laptop' },
              { label: 'Thương hiệu', value: 'Apple' },
              { label: 'Tình trạng', value: 'Like new 99%' },
            ]} />
          </Card>
        </div>
      </Section>

      <Section id="kit-cards" title="Content cards">
        <UiKitCards />
      </Section>

      <Section id="kit-overlays" title="Overlays">
        <Overlays />
      </Section>

      <Section id="kit-icons-section" title={`Icons (${ICON_NAMES.length})`}>
        <div className="ui-kit__icons" id="kit-icons">
          {ICON_NAMES.map((name) => (
            <figure key={name}>
              <Icon name={name} size="lg" />
              <figcaption>{name}</figcaption>
            </figure>
          ))}
          <figure className="ui-kit__danger">
            <Icon name="heart" size="lg" title="danger" />
            <figcaption>heart · danger</figcaption>
          </figure>
        </div>
      </Section>
    </div>
  );
}
