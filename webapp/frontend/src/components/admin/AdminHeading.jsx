/** Title row of an admin page; children are the controls on the right. */
export default function AdminHeading({ title, children }) {
  return (
    <header className="ui-admin-head">
      <h1>{title}</h1>
      {children && <div className="ui-admin-head__side">{children}</div>}
    </header>
  );
}
