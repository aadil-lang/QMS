import { Outlet, Link, useLocation } from 'react-router-dom';
import { useDispatch, useSelector } from 'react-redux';
import {
  LayoutDashboard, Upload, ClipboardList, Settings, BarChart3,
  Menu, X, Bell, ChevronRight, Shield, Activity
} from 'lucide-react';
import { toggleSidebar } from '../features/uiSlice';
import type { RootState } from '../store';
import { clsx } from 'clsx';

const navItems = [
  { to: '/', icon: LayoutDashboard, label: 'Dashboard', exact: true },
  { to: '/upload', icon: Upload, label: 'Log Complaint', exact: false },
  { to: '/complaints', icon: ClipboardList, label: 'Complaints', exact: false },
  { to: '/reports', icon: BarChart3, label: 'Reports', exact: false },
  { to: '/settings', icon: Settings, label: 'Settings', exact: false },
];

export default function Layout() {
  const dispatch = useDispatch();
  const location = useLocation();
  const sidebarOpen = useSelector((state: RootState) => state.ui.sidebarOpen);

  const isDashboard = location.pathname === '/';

  return (
    <div className="flex h-screen bg-slate-950 overflow-hidden">
      {/* ── Sidebar ── */}
      <aside
        className={clsx(
          'flex flex-col bg-slate-900 border-r border-slate-800 transition-all duration-300 z-30 flex-shrink-0',
          sidebarOpen ? 'w-60' : 'w-16'
        )}
      >
        {/* Logo */}
        <div className="flex items-center gap-3 px-4 py-5 border-b border-slate-800">
          <div className="flex items-center justify-center w-9 h-9 bg-brand-600 rounded-lg flex-shrink-0 shadow-lg shadow-brand-600/30">
            <Shield size={18} className="text-white" />
          </div>
          {sidebarOpen && (
            <div className="overflow-hidden">
              <p className="text-sm font-bold text-slate-100 truncate leading-tight">Pharma QMS</p>
              <p className="text-[10px] text-brand-400 font-semibold uppercase tracking-widest">AI Quality System</p>
            </div>
          )}
        </div>

        {/* Nav */}
        <nav className="flex-1 px-2 py-4 space-y-0.5 overflow-y-auto">
          {navItems.map(({ to, icon: Icon, label, exact }) => {
            const active = exact ? isDashboard : location.pathname.startsWith(to);
            return (
              <Link
                key={to}
                to={to}
                title={!sidebarOpen ? label : undefined}
                className={clsx(
                  'flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-all duration-150 group',
                  active
                    ? 'bg-brand-600/15 text-brand-300 border border-brand-600/20'
                    : 'text-slate-400 hover:text-slate-100 hover:bg-slate-800/80 border border-transparent'
                )}
              >
                <Icon
                  size={18}
                  className={clsx(
                    'flex-shrink-0 transition-colors',
                    active ? 'text-brand-400' : 'text-slate-500 group-hover:text-slate-300'
                  )}
                />
                {sidebarOpen && <span className="truncate">{label}</span>}
                {sidebarOpen && active && <ChevronRight size={14} className="ml-auto text-brand-500 flex-shrink-0" />}
              </Link>
            );
          })}
        </nav>

      </aside>

      {/* ── Main ── */}
      <div className="flex-1 flex flex-col overflow-hidden">
        {/* Top Nav */}
        <header className="flex items-center justify-between px-5 py-3.5 bg-slate-900/90 backdrop-blur-sm border-b border-slate-800 flex-shrink-0">
          <div className="flex items-center gap-4">
            {/* Sidebar toggle */}
            <button
              onClick={() => dispatch(toggleSidebar())}
              className="p-1.5 rounded-lg text-slate-400 hover:text-slate-100 hover:bg-slate-800 transition-colors"
              aria-label="Toggle sidebar"
            >
              {sidebarOpen ? <X size={18} /> : <Menu size={18} />}
            </button>

            {/* Breadcrumb */}
            <nav aria-label="Breadcrumb" className="flex items-center gap-2 text-sm">
              <span className="flex items-center gap-1.5 text-slate-500 text-xs">
                <Activity size={13} />
                Pharma QMS
              </span>
              <ChevronRight size={12} className="text-slate-700" />
              <span className="text-slate-200 font-medium text-xs">
                {navItems.find(n => n.exact ? isDashboard : location.pathname.startsWith(n.to))?.label || 'Complaint Details'}
              </span>
            </nav>
          </div>

          {/* Right: actions */}
          <div className="flex items-center gap-3">
            <button
              className="p-1.5 rounded-lg text-slate-400 hover:text-slate-100 hover:bg-slate-800 transition-colors relative"
              aria-label="Notifications"
            >
              <Bell size={17} />
              <span className="absolute top-1 right-1 w-1.5 h-1.5 bg-brand-500 rounded-full" />
            </button>
          </div>
        </header>

        {/* Page Content */}
        <main className="flex-1 overflow-y-auto p-6 animate-fade-in" id="main-content">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
