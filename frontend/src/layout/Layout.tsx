import { useState } from 'react';
import { NavLink } from 'react-router-dom';
import { BookOpen, FileText, Home, Menu, MessageSquare, Scale, ShieldCheck, X } from 'lucide-react';

const navItems = [
  { label: 'Home', to: '/', icon: Home },
  { label: 'Consult', to: '/consult', icon: Scale },
  { label: 'Upload', to: '/upload', icon: FileText },
  { label: 'Chat', to: '/chat', icon: MessageSquare },
  { label: 'Brief', to: '/brief', icon: BookOpen },
  { label: 'About', to: '/about', icon: ShieldCheck },
];

function Layout({ children }: { children: React.ReactNode }) {
  const [mobileOpen, setMobileOpen] = useState(false);

  return (
    <div className="min-h-screen bg-transparent text-slate-900">
      <header className="border-b border-slate-200 bg-white/90 backdrop-blur">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-6 py-4">
          <div className="flex items-center gap-3">
            <div className="rounded-full bg-[#0B1F3A] p-2 text-[#D4AF37]">
              <Scale size={18} />
            </div>
            <div>
              <p className="text-lg font-semibold text-[#0B1F3A]">CounselAI</p>
              <p className="text-sm text-slate-500">Indian legal assistance</p>
            </div>
          </div>
          <nav className="hidden gap-4 md:flex">
            {navItems.map(({ label, to, icon: Icon }) => (
              <NavLink
                key={to}
                to={to}
                className={({ isActive }) => `flex items-center gap-2 rounded-full px-3 py-2 text-sm font-medium transition ${isActive ? 'bg-[#0B1F3A] text-white' : 'text-slate-600 hover:bg-slate-100'}`}
              >
                <Icon size={16} />
                {label}
              </NavLink>
            ))}
          </nav>
          <button type="button" className="rounded-full border border-slate-200 p-2 md:hidden" onClick={() => setMobileOpen((value) => !value)}>
            {mobileOpen ? <X size={18} /> : <Menu size={18} />}
          </button>
        </div>
        {mobileOpen ? (
          <div className="border-t border-slate-200 bg-white px-6 py-3 md:hidden">
            <div className="flex flex-col gap-2">
              {navItems.map(({ label, to, icon: Icon }) => (
                <NavLink
                  key={to}
                  to={to}
                  className={({ isActive }) => `flex items-center gap-2 rounded-full px-3 py-2 text-sm font-medium transition ${isActive ? 'bg-[#0B1F3A] text-white' : 'text-slate-600 hover:bg-slate-100'}`}
                  onClick={() => setMobileOpen(false)}
                >
                  <Icon size={16} />
                  {label}
                </NavLink>
              ))}
            </div>
          </div>
        ) : null}
      </header>
      <main className="mx-auto max-w-7xl px-6 py-8">{children}</main>
      <footer className="border-t border-slate-200 bg-white/70 py-6 text-center text-sm text-slate-500">
        CounselAI • Grounded legal assistance for India
      </footer>
    </div>
  );
}

export default Layout;
