// Content cards of the dev gallery (/__ui). Remove with UiKit in WP17.
import PostCard from '../../components/post/PostCard.jsx';
import SharedPostCard from '../../components/post/SharedPostCard.jsx';
import CommentItem from '../../components/post/CommentItem.jsx';
import CommentComposer from '../../components/post/CommentComposer.jsx';
import ListingRow from '../../components/post/ListingRow.jsx';
import ProductCard from '../../components/post/ProductCard.jsx';
import AiPromptCard from '../../components/social/AiPromptCard.jsx';
import ContactRow from '../../components/social/ContactRow.jsx';
import GroupCard from '../../components/social/GroupCard.jsx';
import UserCard from '../../components/social/UserCard.jsx';
import UserRow from '../../components/social/UserRow.jsx';
import Avatar from '../../components/ui/Avatar.jsx';
import Button from '../../components/ui/Button.jsx';
import StatusBadge from '../../components/ui/StatusBadge.jsx';

const author = { id: 1, fullName: 'Nguyễn Minh Anh', ratingAvg: 4.8 };
// Sample data only for this gallery; the extra fields (description, specs, counters) show the full design.
const post = {
  id: 0, title: 'MacBook Air M1 2020 · 8GB/256GB', price: 16200000, condition: 'LIKE_NEW', conditionPercent: 99,
  location: 'Cầu Giấy, Hà Nội', status: 'AVAILABLE', visibility: 'PUBLIC', author,
  createdAt: new Date(Date.now() - 2 * 3600_000).toISOString(),
  specs: { cpu: 'Apple M1', ramGb: 8, storageGb: 256 },
  description: 'Máy dùng kỹ, pin 92%, sạc 61 lần, fullbox kèm sạc zin. Bảo hành Apple tới 08/2026.',
  images: [{ url: 'a' }, { url: 'b' }, { url: 'c' }], imageCount: 6, viewCount: 245, saveCount: 8,
};
const noop = () => {};

export default function UiKitCards() {
  return (
    <div className="ui-kit__cards">
      <div id="kit-post" style={{ maxWidth: 600 }}>
        <PostCard post={post} isReacted reactionCount={24} onToggleReaction={noop} commentCount={12} isSaved={false} onToggleSave={noop} onMessage={noop}
          menuItems={[{ id: 'a', label: 'Chia sẻ', icon: 'share' }]} />
        <SharedPostCard
          share={{ user: author, createdAt: post.createdAt, caption: 'Máy này giá ổn nè', visibility: 'PUBLIC' }}
          avatar={<Avatar user={author} />}
        >
          <PostCard nested post={{ ...post, images: [], imageCount: 0 }} isReacted={false} reactionCount={0} onToggleReaction={noop} commentCount={0} isSaved onToggleSave={noop} />
        </SharedPostCard>
        <CommentItem user={{ id: 2, fullName: 'Lan Phạm' }} content="Máy còn bảo hành không bạn? Mình ở Đống Đa, qua xem được không?"
          time="15 phút" actions={[{ label: 'Trả lời' }, { label: 'Báo cáo' }]} />
        <CommentComposer user={author} value="" onChange={noop} onSubmit={(e) => e.preventDefault()} />
      </div>
      <div id="kit-more" style={{ maxWidth: 880 }}>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 192px) 282px', gap: 16, margin: '16px 0' }}>
          <ProductCard to="#" badge="Like new" price="16.200.000đ" title="MacBook Air M1" meta="Đống Đa · 5 giờ" />
          <ProductCard to="#" badge="99%" price="11.500.000đ" title="iPhone 13 128GB" meta="Hà Nội · 2 giờ" />
          <GroupCard group={{ id: 1, name: 'Hội Laptop cũ Hà Nội' }} sub="Công khai · 12,4K thành viên"
            action={<Button variant="soft" size="sm" block>Tham gia nhóm</Button>} />
          <UserCard user={author} sub="★ 4.8" actions={<>
            <Button variant="soft" size="sm" icon="message-square">Nhắn tin</Button>
            <Button variant="secondary" size="sm">Bỏ theo dõi</Button>
          </>} />
        </div>
        <ListingRow title="MacBook Air M1 2020" badge={<StatusBadge tone="success">Đang bán</StatusBadge>}
          price="16.200.000đ" meta="Nguyễn Minh Anh · Cầu Giấy, Hà Nội" note="2 giờ"
          actions={<><Button size="sm" icon="message-square">Nhắn tin</Button>
            <Button variant="secondary" size="sm" icon="bookmark">Bỏ lưu</Button></>} />
        <div style={{ width: 300, marginTop: 16 }}>
          <AiPromptCard />
          <UserRow user={author} sub="★ 4.9 · Chuyên MacBook" action={<Button variant="soft" size="sm" icon="user-plus">Theo dõi</Button>} />
          <ContactRow user={author} online />
        </div>
      </div>
    </div>
  );
}
