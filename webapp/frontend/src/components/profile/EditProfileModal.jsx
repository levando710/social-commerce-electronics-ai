import Modal from '../ui/Modal.jsx';
import ProfileForm from './ProfileForm.jsx';

/** "Chỉnh sửa hồ sơ" (flow 03, screen 5). */
export default function EditProfileModal({ onClose }) {
  return (
    <Modal title="Chỉnh sửa hồ sơ" width={640} onClose={onClose}>
      <ProfileForm onCancel={onClose} onSaved={onClose} />
    </Modal>
  );
}
