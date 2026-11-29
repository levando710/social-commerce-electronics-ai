import './PageLayouts.css';

const join = (...names) => names.filter(Boolean).join(' ');

/** Home: left navigation 300, feed 600, right rail 300. */
export function FeedLayout({ left, right, children }) {
  return (
    <div className="ui-feed-layout">
      <div className="ui-layout__side ui-feed-layout__left">{left}</div>
      <section className="ui-layout__main">{children}</section>
      <aside className="ui-layout__side ui-feed-layout__right">{right}</aside>
    </div>
  );
}

/** Left navigation 300 + content 880. */
export function NavPageLayout({ nav, title, actions, children, className }) {
  return (
    <div className={join('ui-nav-layout', className)}>
      <div className="ui-layout__side ui-nav-layout__nav">{nav}</div>
      <section className="ui-layout__main">
        {title && (
          <header className="ui-layout__header">
            <h1 className="ui-layout__title">{title}</h1>
            {actions}
          </header>
        )}
        {children}
      </section>
    </div>
  );
}

/** White 340px sidebar reaching the bottom of the page (marketplace, groups). */
export function SidebarLayout({ sidebar, children }) {
  return (
    <div className="ui-sidebar-layout">
      <aside className="ui-sidebar-layout__sidebar">{sidebar}</aside>
      <section className="ui-layout__main ui-sidebar-layout__main">{children}</section>
    </div>
  );
}

/** One centred 680px column. */
export function CenteredLayout({ children, className }) {
  return <div className={join('ui-centered-layout', className)}>{children}</div>;
}
