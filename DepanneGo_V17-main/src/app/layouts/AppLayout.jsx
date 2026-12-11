import React, { useEffect } from 'react';
import { ArrowLeft, Bell, ChevronRight, LogOut, Menu, X } from 'lucide-react';
import Logo from '../../components/common/Logo.jsx';
import ThemeSwitch from '../../components/common/ThemeSwitch.jsx';
import { getNavItemsByRole } from '../../constants/navigation.js';
import { ALL_ROLES } from '../../constants/roles.js';
import { useAuth } from '../../context/AuthContext.jsx';
import { useNavigation } from '../../context/NavigationContext.jsx';
import { useToast } from '../../context/ToastContext.jsx';

export function PageHeader({ title, backTarget = null, headerClass = '', backClass = '' }) {
  const { role } = useAuth();
  const { go, goBack, setMenuOpen } = useNavigation();

  return (
    <header className={`app-header ${headerClass}`}>
      {backTarget ? (
        <button
          type="button"
          className={`back ${backClass}`}
          onClick={() => goBack(backTarget)}
          aria-label="Retour"
        >
          <ArrowLeft size={19} />
        </button>
      ) : (
        <button
          type="button"
          className="back mobile-only"
          onClick={() => setMenuOpen(true)}
          aria-label="Menu"
        >
          <Menu size={20} />
        </button>
      )}
      <div className="header-brand-mobile">
        <Logo />
      </div>
      {title && <span className="header-title">{title}</span>}
      <div className="header-right-actions">
        <ThemeSwitch />
        <span className="role-badge-chip">{role}</span>
        <button
          type="button"
          className="header-bell"
          onClick={() => go('notifications')}
          aria-label="Notifications"
        >
          <Bell size={18} />
          <i />
        </button>
      </div>
    </header>
  );
}

export default function AppLayout({ isAuthOrIntro, children }) {
  const { role, setRole, logout } = useAuth();
  const { screen, menuOpen, setMenuOpen, go, navigateByRole } = useNavigation();
  const { toast, notify } = useToast();
  const navItems = getNavItemsByRole(role);

  useEffect(() => {
    if (!menuOpen) return undefined;
    const onKeyDown = (e) => {
      if (e.key === 'Escape') setMenuOpen(false);
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [menuOpen, setMenuOpen]);

  return (
    <div className={`app-shell ${isAuthOrIntro ? 'is-intro' : 'is-workspace'}`}>
      {!isAuthOrIntro && (
        <aside className="desktop-sidebar">
          <div className="sidebar-brand">
            <Logo />
            <span className="sidebar-badge">{role}</span>
          </div>

          <div className="sidebar-section-title">NAVIGATION</div>
          <nav className="sidebar-nav">
            {navItems.map((item) => {
              const Icon = item.icon;
              return (
                <button
                  type="button"
                  key={item.id}
                  className={`sidebar-link ${screen === item.id ? 'active' : ''}`}
                  onClick={() => go(item.id)}
                >
                  <Icon size={18} />
                  <span>{item.label}</span>
                </button>
              );
            })}
          </nav>

          <div className="sidebar-section-title">CHANGER D’ESPACE</div>
          <div className="sidebar-roles">
            {ALL_ROLES.map((r) => (
              <button
                type="button"
                key={r}
                className={`sidebar-role-btn ${role === r ? 'selected' : ''}`}
                onClick={() => {
                  setRole(r);
                  navigateByRole(r);
                  notify(`Espace ${r} activé`);
                }}
              >
                {r}
              </button>
            ))}
          </div>

          <button
            type="button"
            className="sidebar-logout"
            onClick={() => {
              logout();
              go('login');
            }}
          >
            <LogOut size={16} /> Déconnexion
          </button>
        </aside>
      )}

      <main className="main-viewport">
        <div className="screen-anim" key={screen}>
          {children}
        </div>

        {!isAuthOrIntro && (
          <nav className="bottom-nav">
            {navItems.slice(0, 5).map((item) => {
              const Icon = item.icon;
              return (
                <button
                  type="button"
                  key={item.id}
                  className={screen === item.id ? 'tab-active' : ''}
                  onClick={() => go(item.id)}
                >
                  <Icon size={19} />
                  <small>{item.label}</small>
                </button>
              );
            })}
          </nav>
        )}
      </main>

      {menuOpen && (
        <div className="overlay" onClick={() => setMenuOpen(false)}>
          <aside className="drawer" onClick={(e) => e.stopPropagation()}>
            <div className="drawer-top">
              <Logo />
              <button
                type="button"
                className="back"
                onClick={() => setMenuOpen(false)}
                aria-label="Fermer le menu"
              >
                <X />
              </button>
            </div>
            <div className="role-label">THÈME</div>
            <div className="drawer-theme">
              <ThemeSwitch />
            </div>
            <div className="role-label">ESPACE UTILISATEUR</div>
            {ALL_ROLES.map((r) => (
              <button
                type="button"
                key={r}
                className={`role-option ${role === r ? 'role-selected' : ''}`}
                onClick={() => {
                  setRole(r);
                  navigateByRole(r);
                  notify(`Espace ${r} sélectionné`);
                }}
              >
                {r}
                <ChevronRight size={16} />
              </button>
            ))}
            <div className="role-label">NAVIGATION</div>
            {navItems.map((item) => (
              <button type="button" className="drawer-link" key={item.id} onClick={() => go(item.id)}>
                {item.label}
                <ChevronRight size={16} />
              </button>
            ))}
            <button
              type="button"
              className="logout"
              onClick={() => {
                setMenuOpen(false);
                logout();
                go('login');
              }}
            >
              <LogOut size={17} /> Déconnexion
            </button>
          </aside>
        </div>
      )}

      {toast && <div className="toast">{toast}</div>}
    </div>
  );
}
