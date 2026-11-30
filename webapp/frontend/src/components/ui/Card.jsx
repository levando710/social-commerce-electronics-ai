import './Card.css';

/** variant: plain | raised (card shadow) | panel (bordered, 20px padding). */
export default function Card({ variant = 'plain', as: Tag = 'div', className = '', children, ...rest }) {
  return (
    <Tag className={`ui-card ui-card--${variant} ${className}`.trim()} {...rest}>{children}</Tag>
  );
}
