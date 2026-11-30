import { Route, Routes } from 'react-router-dom';
import AdminAudit from '../components/admin/AdminAudit.jsx';
import AdminCatalog from '../components/admin/AdminCatalog.jsx';
import AdminDashboard from '../components/admin/AdminDashboard.jsx';
import AdminGroups from '../components/admin/AdminGroups.jsx';
import AdminKnowledgeBase from '../components/admin/AdminKnowledgeBase.jsx';
import AdminPricing from '../components/admin/AdminPricing.jsx';
import AdminReports from '../components/admin/AdminReports.jsx';
import AdminUsers from '../components/admin/AdminUsers.jsx';
import AdminShell from '../components/layout/AdminShell.jsx';
import { FEATURES } from '../features.js';
import './Admin.css';

/** Trang quản trị (ADM-01..07, 12, 13, khóa nhóm). */
export default function Admin() {
  return (
    <AdminShell>
      <Routes>
        <Route index element={<AdminDashboard />} />
        <Route path="reports" element={<AdminReports />} />
        <Route path="users" element={<AdminUsers />} />
        <Route path="groups" element={<AdminGroups />} />
        <Route path="catalog" element={<AdminCatalog />} />
        <Route path="audit" element={<AdminAudit />} />
        {FEATURES.pricingAdmin && <Route path="pricing" element={<AdminPricing />} />}
        {FEATURES.knowledgeBase && <Route path="knowledge" element={<AdminKnowledgeBase />} />}
      </Routes>
    </AdminShell>
  );
}
