import Button from '../ui/Button.jsx';
import Card from '../ui/Card.jsx';
import EmptyState from '../ui/EmptyState.jsx';
import AdminHeading from './AdminHeading.jsx';

/**
 * Chatbot knowledge base (flow 09, screen 6). Static frame behind FEATURES.knowledgeBase (off).
 * The vector re-sync of the same screen already works and sits on the overview.
 * TODO(backend): no API lists, adds or removes documents.
 */
export default function AdminKnowledgeBase() {
  return (
    <>
      <AdminHeading title="Knowledge Base chatbot">
        <Button size="sm" icon="upload" disabled>Thêm tài liệu</Button>
      </AdminHeading>
      <Card variant="raised">
        <EmptyState icon="book" title="Chưa có tài liệu tri thức" text="Màn hình này chờ API quản lý tài liệu." />
      </Card>
    </>
  );
}
