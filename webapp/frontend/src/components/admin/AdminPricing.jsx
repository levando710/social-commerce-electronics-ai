import Button from '../ui/Button.jsx';
import Card from '../ui/Card.jsx';
import EmptyState from '../ui/EmptyState.jsx';
import AdminHeading from './AdminHeading.jsx';

/**
 * Pricing training data (flow 09, screen 5). Static frame behind FEATURES.pricingAdmin (off).
 * TODO(backend): no API for the model, its versions, the CSV import or retraining, so nothing is filled in.
 */
export default function AdminPricing() {
  return (
    <>
      <AdminHeading title="Dữ liệu huấn luyện định giá" />
      <Card variant="raised" className="ui-admin-reindex">
        <span><strong>Mô hình định giá</strong><span>Chưa có dữ liệu</span></span>
        <Button variant="secondary" size="sm" icon="upload" disabled>Nhập CSV</Button>
        <Button variant="ai" size="sm" icon="refresh" disabled>Huấn luyện lại</Button>
      </Card>
      <Card variant="raised">
        <EmptyState icon="database" title="Chưa có dữ liệu định giá" text="Màn hình này chờ API của dịch vụ định giá." />
      </Card>
    </>
  );
}
