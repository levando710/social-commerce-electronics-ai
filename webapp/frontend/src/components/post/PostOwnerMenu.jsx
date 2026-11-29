import { useNavigate } from 'react-router-dom';
import IconButton from '../ui/IconButton.jsx';
import PopoverMenu from '../ui/PopoverMenu.jsx';

const LABEL = 'Tuỳ chọn bài đăng';

/**
 * The "..." menu of one of my posts. `post` is a PostSummary; the callbacks run the requests.
 * A post removed by an administrator can only be deleted (the server refuses every edit).
 */
export default function PostOwnerMenu({ post, onVisibility, onStatus, onSell, onShare, onDelete }) {
  const navigate = useNavigate();
  const removed = post.status === 'REMOVED';
  const toPublic = post.visibility !== 'PUBLIC';
  const items = [
    !removed && { id: 'edit', label: 'Sửa bài đăng', icon: 'pencil', onSelect: () => navigate(`/posts/${post.id}/edit`) },
    !removed && !post.group && {
      id: 'visibility', label: 'Chế độ hiển thị', icon: 'globe',
      sub: toPublic ? 'Đang: Bạn bè › đổi sang Công khai' : 'Đang: Công khai › đổi sang Bạn bè',
      onSelect: () => onVisibility(toPublic ? 'PUBLIC' : 'FRIENDS'),
    },
    // TODO(design): the menu of the design only hides; a hidden post needs the way back.
    !removed && (post.status === 'HIDDEN'
      ? { id: 'show', label: 'Hiện bài', icon: 'eye', onSelect: () => onStatus('AVAILABLE') }
      : { id: 'hide', label: 'Ẩn bài', icon: 'eye-off', onSelect: () => onStatus('HIDDEN') }),
    !removed && (post.status === 'SOLD'
      ? { id: 'available', label: 'Chuyển sang đang bán', icon: 'refresh', onSelect: () => onStatus('AVAILABLE') }
      : { id: 'sold', label: 'Đánh dấu đã bán', icon: 'check', onSelect: onSell }),
    // TODO(design): sharing is not in this menu of the design; kept from the previous list (inventory 6).
    !removed && post.status !== 'HIDDEN' && { id: 'share', label: 'Chia sẻ', icon: 'share', onSelect: onShare },
    { id: 'delete', label: 'Xóa bài', icon: 'trash', danger: true, onSelect: onDelete },
  ];
  return (
    <PopoverMenu
      label={LABEL}
      items={items}
      trigger={(props) => <IconButton icon="more-horizontal" label={LABEL} size="sm" {...props} />}
    />
  );
}
