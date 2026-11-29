import { useRef } from 'react';

export const IMAGE_TYPES = ['image/jpeg', 'image/png', 'image/webp'];
export const MAX_IMAGE_BYTES = 5 * 1024 * 1024;

/** The limits of UPL-01, checked before uploading. */
export const isAcceptedImage = (file) => IMAGE_TYPES.includes(file.type) && file.size <= MAX_IMAGE_BYTES;

/**
 * Hidden file input behind any trigger: children(open) renders the button that calls open().
 * onFiles receives the chosen files; the same file can be chosen again.
 */
export default function FilePicker({ onFiles, accept = IMAGE_TYPES.join(','), multiple = false, children }) {
  const input = useRef(null);
  return (
    <>
      {children(() => input.current.click())}
      <input
        ref={input} type="file" accept={accept} multiple={multiple} hidden
        onChange={(e) => {
          const files = [...e.target.files];
          e.target.value = '';
          if (files.length) onFiles(files);
        }}
      />
    </>
  );
}
