import { Link } from 'react-router-dom';
import { CenteredLayout } from '../components/layout/PageLayouts.jsx';
import Button from '../components/ui/Button.jsx';
import Card from '../components/ui/Card.jsx';
import EmptyState from '../components/ui/EmptyState.jsx';

/** Unknown address. */
export default function NotFound() {
  return (
    <CenteredLayout>
      <Card variant="raised">
        <EmptyState
          icon="eye-off" tone="warning" title="Không tìm thấy trang"
          text="Đường dẫn không tồn tại hoặc nội dung đã bị gỡ."
          actions={<Button as={Link} to="/">Về Bảng tin</Button>}
        />
      </Card>
    </CenteredLayout>
  );
}
