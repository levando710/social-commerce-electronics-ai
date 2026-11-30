import { useState } from 'react';
import { api } from '../../api/client.js';
import { useToast } from '../../context/ToastContext.jsx';
import Button from '../ui/Button.jsx';
import Modal from '../ui/Modal.jsx';
import Select from '../ui/Select.jsx';

/**
 * "Đánh dấu đã bán": when people have messaged about the post, asks (optionally) who bought it.
 * `act(fn, message)` is the caller's "run, reload, toast". Returns { start, dialog }.
 */
export function useMarkSold(postId, act) {
  const toast = useToast();
  const [candidates, setCandidates] = useState(null);
  const [buyerId, setBuyerId] = useState('');

  const sell = (id) => act(async () => {
    await api.patch(`/posts/${postId}/status`, { status: 'SOLD', buyerId: id ? Number(id) : null });
    setCandidates(null);
  }, 'Đã đánh dấu đã bán');

  // Asking for the candidates does not go through `act`: it reloads the post and would close the dialog.
  const start = async () => {
    try {
      const found = await api.get(`/posts/${postId}/buyer-candidates`);
      if (found.length) { setBuyerId(''); setCandidates(found); } else await sell('');
    } catch (e) {
      toast.error(e);
    }
  };

  const close = () => setCandidates(null);
  // TODO(design): the buyer choice is not in the design.
  const dialog = candidates && (
    <Modal title="Đánh dấu đã bán" onClose={close}>
      <Select label="Bán cho ai?" value={buyerId} onChange={(e) => setBuyerId(e.target.value)}>
        <option value="">Không ghi nhận</option>
        {candidates.map((c) => <option key={c.id} value={c.id}>{c.fullName}</option>)}
      </Select>
      <div className="ui-modal__footer">
        <Button variant="secondary" onClick={close}>Hủy</Button>
        <Button icon="check" onClick={() => sell(buyerId)}>Xác nhận đã bán</Button>
      </div>
    </Modal>
  );

  return { start, dialog };
}
