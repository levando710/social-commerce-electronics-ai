import Icon from './Icon.jsx';
import './Button.css';

/**
 * variant: primary | secondary | ai | soft | danger | ghost | ghost-danger; size: md | sm.
 * `icon` is an icon name shown before the label. `as` renders a link instead (e.g. as={Link} to="/").
 * A real button defaults to type="button": pass type="submit" inside forms.
 */
export default function Button({
  variant = 'primary', size = 'md', icon, block = false, disabled = false, as: Tag = 'button',
  className = '', children, type, onClick, ...rest
}) {
  const isButton = Tag === 'button';
  const cls = ['ui-btn', `ui-btn--${variant}`, `ui-btn--${size}`, block && 'ui-btn--block',
    disabled && 'ui-btn--disabled', className].filter(Boolean).join(' ');
  return (
    <Tag
      className={cls}
      type={isButton ? type || 'button' : type}
      disabled={isButton ? disabled : undefined}
      aria-disabled={!isButton && disabled ? true : undefined}
      onClick={!isButton && disabled ? (e) => e.preventDefault() : onClick}
      {...rest}
    >
      {icon && <Icon name={icon} size="sm" />}
      {children}
    </Tag>
  );
}
