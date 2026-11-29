import { useState } from 'react';
import { api } from '../../api/client.js';
import { useToast } from '../../context/ToastContext.jsx';
import FilePicker, { isAcceptedImage } from '../ui/FilePicker.jsx';

/** Picks and uploads one group cover (UPL-01, purpose GROUP). children(open, busy) draws the trigger. */
export default function CoverPicker({ onChange, onBusyChange, children }) {
  const toast = useToast();
  const [busy, setBusy] = useState(false);
  const pick = async ([file]) => {
    if (!isAcceptedImage(file)) {
      toast.error({ message: 'Ảnh phải là JPG/PNG/WEBP và tối đa 5 MB.' });
      return;
    }
    setBusy(true);
    onBusyChange?.(true);
    try {
      const [uploaded] = await api.upload('GROUP', [file]);
      onChange(uploaded);
    } catch (e) {
      toast.error(e);
    } finally {
      setBusy(false);
      onBusyChange?.(false);
    }
  };
  return <FilePicker onFiles={pick}>{(open) => children(open, busy)}</FilePicker>;
}
