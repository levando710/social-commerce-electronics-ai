import { useEffect } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { api } from '../api/client.js';
import AiBanner, { assistantUrl } from '../components/ai/AiBanner.jsx';
import { ErrorBox, Loading, Pager, useLoad } from '../components/common.jsx';
import { SidebarLayout } from '../components/layout/PageLayouts.jsx';
import FilterPanel, { badPriceRange, filtersFrom } from '../components/market/FilterPanel.jsx';
import PostLink from '../components/post/PostLink.jsx';
import ProductCard from '../components/post/ProductCard.jsx';
import Button from '../components/ui/Button.jsx';
import Card from '../components/ui/Card.jsx';
import EmptyState from '../components/ui/EmptyState.jsx';
import { useAuth } from '../context/AuthContext.jsx';
import { CONDITIONS, money, timeShort } from '../utils.js';
import './Search.css';

const PAGE_SIZE = 12;

/** POST-08 — "Chợ" (flow 05, screen 1): filters on the left, a grid of listings. */
export default function Search() {
  const [params, setParams] = useSearchParams();
  const filters = filtersFrom(params);
  const { q } = filters;
  const categories = useLoad(() => api.get('/categories'), []);
  const flatCats = (categories.data || []).flatMap((c) => [c, ...c.children.map((ch) => ({ ...ch, name: '— ' + ch.name }))]);

  const result = useLoad(() => (badPriceRange(filters)
    ? Promise.resolve(null)
    : api.get('/posts/search', { ...filters, page: params.get('page') || 0, size: PAGE_SIZE })), [params.toString()]);
  const items = result.data?.items;

  // Báo cho phần gợi ý biết người dùng đang tìm gì. Lỗi ở đây không ảnh hưởng tới việc tìm kiếm.
  const { user } = useAuth();
  const categorySlug = flatCats.find((c) => String(c.id) === filters.categoryId)?.slug;
  useEffect(() => {
    if (!user || (!q && !categorySlug)) return;
    api.post('/ai/searches', { query: q.slice(0, 200), categorySlug: categorySlug || null }).catch(() => {});
  }, [user?.id, q, categorySlug]); // eslint-disable-line react-hooks/exhaustive-deps

  return (
    <SidebarLayout sidebar={<FilterPanel params={params} setParams={setParams} categories={flatCats} />}>
      <header className="ui-layout__header">
        {/* TODO(design): the design only shows the heading of a text search. */}
        <h2 className="ui-layout__title ui-market__title">{q ? `Kết quả cho “${q}”` : 'Tất cả bài đăng'}</h2>
        {result.data && <span className="ui-note">{result.data.totalItems} bài đăng</span>}
      </header>
      <AiBanner question={q} />
      <ErrorBox error={result.error} />
      {result.loading && !result.data && <Loading />}
      {items?.length === 0 && (
        <Card>
          <EmptyState
            icon="search" title="Không tìm thấy bài phù hợp" text="Thử bỏ bớt bộ lọc, mở rộng khoảng giá hoặc hỏi AI gợi ý."
            actions={(
              <>
                <Button variant="secondary" onClick={() => setParams(new URLSearchParams())}>Xóa bộ lọc</Button>
                <Button as={Link} to={assistantUrl(q)} variant="ai" icon="sparkles">Hỏi AI</Button>
              </>
            )}
          />
        </Card>
      )}
      <div className="ui-market__grid">
        {items?.map((post) => (
          <ProductCard
            key={post.id} as={PostLink} id={post.id} image={post.thumbnailUrl || post.images?.[0]?.url}
            badge={CONDITIONS[post.condition]} price={money(post.price)} title={post.title}
            meta={[post.location, timeShort(post.createdAt)].filter(Boolean).join(' · ')}
          />
        ))}
      </div>
      <Pager
        page={result.data}
        onChange={(p) => { const n = new URLSearchParams(params); n.set('page', p); setParams(n); window.scrollTo(0, 0); }}
      />
    </SidebarLayout>
  );
}
