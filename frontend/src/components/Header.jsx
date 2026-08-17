export default function Header({ status }) {
  return (
    <header className="site-header">
      <div className="wrap header-row">
        <a className="brand" href="/">
          <span className="brand-mark">✓</span>
          <span className="brand-name">Sach Check</span>
        </a>
        <nav className="header-nav">
          <a href="#recent">Recently checked</a>
          <a href="#how">How it works</a>
          <span className={`status-pill ${status}`}>
            <span className="status-dot" />
            {status === "online" ? "Live" : status === "offline" ? "Offline" : "…"}
          </span>
        </nav>
      </div>
    </header>
  );
}
