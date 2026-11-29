// Overlay demos of the development gallery (/__ui). Remove in WP17.
import { useState } from 'react';
import { Button, ConfirmDialog, IconButton, Modal, PopoverMenu, TextArea } from '../../components/ui/index.js';
import { useToast } from '../../context/ToastContext.jsx';

export default function UiKitOverlays() {
  const toast = useToast();
  const [open, setOpen] = useState(null);
  const close = () => setOpen(null);
  return (
    <div className="ui-kit__row">
      <Button variant="secondary" id="kit-open-modal" onClick={() => setOpen('modal')}>Modal 520</Button>
      <Button variant="secondary" id="kit-open-icon" onClick={() => setOpen('icon')}>Modal có icon</Button>
      <Button variant="secondary" id="kit-open-confirm" onClick={() => setOpen('confirm')}>ConfirmDialog</Button>
      <PopoverMenu
        label="Thao tác"
        trigger={(props) => <IconButton icon="more-horizontal" label="Thêm" id="kit-open-menu" {...props} />}
        items={[
          { id: 'share', icon: 'share', label: 'Chia sẻ trang cá nhân' },
          { id: 'visibility', icon: 'globe', label: 'Chế độ hiển thị', sub: 'Đang: Công khai › đổi sang Bạn bè' },
          { id: 'report', icon: 'flag', label: 'Báo cáo người dùng', onSelect: () => setOpen('modal') },
          { id: 'block', icon: 'ban', label: 'Chặn', danger: true, onSelect: () => setOpen('confirm') },
        ]}
      />
      <Button variant="secondary" id="kit-toast" onClick={() => {
        toast.push('Đã lưu đánh giá');
        toast.error({ message: 'Không thể tải dữ liệu', code: 'NETWORK_ERROR' });
      }}>Toast</Button>

      {open === 'modal' && (
        <Modal
          title="Đánh giá người bán"
          width={520}
          onClose={close}
          footer={(
            <>
              <Button variant="ghost-danger" className="ui-modal__footer-start">Xóa đánh giá</Button>
              <Button variant="secondary" onClick={close}>Hủy</Button>
              <Button id="kit-nested" onClick={() => setOpen('nested')}>Gửi đánh giá</Button>
            </>
          )}
        >
          <TextArea aria-label="Nhận xét" defaultValue="Người bán nhiệt tình, máy đúng mô tả. Giao dịch nhanh gọn!" />
        </Modal>
      )}
      {open === 'nested' && (
        <Modal title="Lớp dưới" onClose={close}>
          <Button id="kit-open-inner" onClick={() => setOpen('both')}>Mở lớp trên</Button>
        </Modal>
      )}
      {open === 'both' && (
        <>
          <Modal title="Lớp dưới" onClose={close}><p>Nội dung</p></Modal>
          <Modal title="Lớp trên" onClose={() => setOpen('nested')}><p>Esc chỉ đóng lớp này.</p></Modal>
        </>
      )}
      {open === 'icon' && (
        <Modal title="Khoá tài khoản Hoang Vu" icon="lock" iconTone="danger" onClose={close}>
          <TextArea label="Lý do" />
        </Modal>
      )}
      {open === 'confirm' && (
        <ConfirmDialog
          icon="ban"
          title="Chặn Nguyễn Minh Anh?"
          bullets={[
            'Hai bên sẽ không thấy bài đăng, bình luận và trang cá nhân của nhau.',
            'Không thể nhắn tin hay đánh giá nhau.',
            'Theo dõi giữa hai người sẽ bị hủy.',
          ]}
          confirmLabel="Chặn"
          confirmIcon="ban"
          onConfirm={close}
          onCancel={close}
        />
      )}
    </div>
  );
}
