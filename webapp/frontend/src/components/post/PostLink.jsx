import { Link, useLocation } from 'react-router-dom';

/**
 * Link mở bài dạng lớp phủ: giữ trang hiện tại làm nền (state.background) để trang nền không bị thay.
 * Đang ở trong lớp phủ thì giữ nguyên nền cũ.
 */
export default function PostLink({ id, extraState, ...props }) {
  const location = useLocation();
  return (
    <Link to={`/posts/${id}`} state={{ background: location.state?.background || location, ...extraState }} {...props} />
  );
}
