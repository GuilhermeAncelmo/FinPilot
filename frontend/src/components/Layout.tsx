import { useState, type ReactNode } from 'react';
import {
  ArrowDownCircle, ArrowUpCircle, Calendar, Calculator, LayoutDashboard,
  LogOut, Plus, Target, TrendingUp,
} from 'lucide-react';
import { NavLink } from 'react-router-dom';
import { useTransactionModal } from '../contexts/useTransactionModal';

const navigation = [
  { icon: LayoutDashboard, label: 'Painel', path: '/' },
  { icon: ArrowUpCircle, label: 'Rendas', path: '/rendas' },
  { icon: ArrowDownCircle, label: 'Gastos', path: '/gastos' },
  { icon: Calculator, label: 'Simulador', path: '/simulator' },
  { icon: Calendar, label: 'Planejamento', path: '/planner' },
  { icon: Target, label: 'Metas', path: '/goals' },
  { icon: TrendingUp, label: 'Insights', path: '/insights' },
];

export function Layout({ children, username, onSignOut }: {
  children: ReactNode;
  username: string;
  onSignOut: () => Promise<void>;
}) {
  const { openModal } = useTransactionModal();
  const [signOutError, setSignOutError] = useState(false);
  const [signingOut, setSigningOut] = useState(false);

  async function signOut() {
    setSignOutError(false);
    setSigningOut(true);
    try {
      await onSignOut();
    } catch {
      setSignOutError(true);
      setSigningOut(false);
    }
  }

  return (
    <div className="min-h-dvh bg-[#050810] text-[#F8FAFC] md:flex">
      <aside className="border-b border-white/5 md:sticky md:top-0 md:h-dvh md:w-56 md:shrink-0 md:border-b-0 md:border-r">
        <p className="px-4 pt-4 text-xl font-bold md:px-6 md:py-8">FinPilot</p>
        <nav aria-label="Navegação principal" className="flex gap-1 overflow-x-auto px-3 py-2 md:flex-col md:overflow-visible">
          {navigation.map(({ icon: Icon, label, path }) => (
            <NavLink key={path} to={path} end
              className={({ isActive }) => 'flex shrink-0 items-center gap-2 rounded-xl px-3 py-2.5 text-sm font-medium ' +
                (isActive ? 'bg-brand-blue text-white' : 'text-secondary hover:bg-white/5 hover:text-white')}>
              <Icon size={18} />
              {label}
            </NavLink>
          ))}
        </nav>
      </aside>

      <div className="min-w-0 flex-1">
        <header className="flex flex-wrap items-center justify-between gap-2 border-b border-white/5 px-4 py-3 md:px-8">
          <button onClick={() => openModal('EXPENSE')}
            className="flex min-h-11 items-center gap-2 rounded-xl bg-brand-blue px-3 text-sm font-bold text-white">
            <Plus size={18} /> Nova transação
          </button>
          <div className="flex min-w-0 items-center gap-2 text-sm">
            <span className="hidden max-w-40 truncate text-secondary sm:inline">{username}</span>
            <button disabled={signingOut} onClick={signOut}
              className="flex min-h-11 items-center gap-2 rounded-xl px-3 text-secondary hover:bg-white/5 hover:text-white">
              <LogOut size={16} /> Sair
            </button>
          </div>
          {signOutError && <p role="alert" className="w-full text-sm text-brand-red">Não foi possível sair. Tente novamente.</p>}
        </header>
        <main className="mx-auto max-w-[1600px] px-4 py-5 md:p-8">{children}</main>
      </div>
    </div>
  );
}
