import { useEffect, useState } from 'react';
import { TrendingDown, TrendingUp, Wallet } from 'lucide-react';
import { Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { formatDate, formatMoney, request, today, type DashboardData } from '../api';
import { GlassCard } from '../components/ui/GlassCard';
import { KpiCard } from '../components/ui/KpiCard';
import { useTransactionModal } from '../contexts/useTransactionModal';

export function Dashboard() {
  const { refreshTrigger } = useTransactionModal();
  const [month, setMonth] = useState(() => today().slice(0, 7));
  const [result, setResult] = useState<{ key: string; data: DashboardData | null }>();
  const key = month + ':' + refreshTrigger;
  const current = result?.key === key ? result : undefined;

  useEffect(() => {
    const controller = new AbortController();
    request<DashboardData>('dashboard/?' + new URLSearchParams({ month }), { signal: controller.signal })
      .then((data) => setResult({ key, data }))
      .catch(() => {
        if (!controller.signal.aborted) setResult({ key, data: null });
      });
    return () => controller.abort();
  }, [month, key]);

  const data = current?.data;
  const summary = data?.summary;
  const chart = data?.chartData.map((item) => ({
    month: item.month.slice(5) + '/' + item.month.slice(2, 4),
    Receitas: Number(item.income),
    Despesas: Number(item.expenses),
  }));

  return (
    <section className="space-y-5">
      <header className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-2xl font-bold sm:text-3xl">Visão geral</h1>
        <label className="flex items-center gap-2 text-sm text-secondary">
          Mês
          <input type="month" min="0002-01" max="9998-12" value={month}
            onChange={(event) => {
              if (event.currentTarget.validity.valid && event.currentTarget.value) {
                setMonth(event.currentTarget.value);
              }
            }}
            className="min-h-11 rounded-xl border border-white/10 bg-[#0B1220] px-3 text-white [color-scheme:dark]" />
        </label>
      </header>

      {!current && <p role="status" className="text-secondary">Carregando painel…</p>}
      {current?.data === null && <p role="alert" className="text-brand-red">Não foi possível carregar o painel.</p>}
      {data && summary && (
        <>
          <div className="grid gap-3 sm:grid-cols-3">
            <KpiCard title="Saldo do mês" value={formatMoney(summary.balance)} icon={Wallet} color="blue" />
            <KpiCard title="Receitas" value={formatMoney(summary.totalIncome)} icon={TrendingUp} color="green" />
            <KpiCard title="Despesas" value={formatMoney(summary.totalExpenses)} icon={TrendingDown} color="red" />
          </div>

          <GlassCard className="min-w-0 p-3 sm:p-6">
            <h2 className="mb-4 text-lg font-bold">Fluxo de caixa</h2>
            <div className="h-64 w-full sm:h-80">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={chart}>
                  <CartesianGrid vertical={false} stroke="rgba(255,255,255,0.08)" />
                  <XAxis dataKey="month" tick={{ fill: '#94A3B8', fontSize: 11 }} minTickGap={12} />
                  <YAxis tick={{ fill: '#94A3B8', fontSize: 11 }} width={48} />
                  <Tooltip formatter={(value) => formatMoney(String(value))}
                    contentStyle={{ backgroundColor: '#0B1220', borderRadius: 12 }} />
                  <Area dataKey="Receitas" stroke="#3B82F6" fill="#3B82F6" fillOpacity={0.2} />
                  <Area dataKey="Despesas" stroke="#EF4444" fill="#EF4444" fillOpacity={0.2} />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </GlassCard>

          <div className="grid gap-4 lg:grid-cols-2">
            <GlassCard className="p-4 sm:p-6">
              <h2 className="mb-3 text-lg font-bold">Lançamentos recentes do mês</h2>
              {data.recentTransactions.length === 0 && <p className="text-secondary">Nenhum lançamento neste mês.</p>}
              <ul className="divide-y divide-white/5">
                {data.recentTransactions.map((item) => (
                  <li key={item.id} className="flex flex-wrap items-center justify-between gap-x-4 gap-y-1 py-2">
                    <div className="min-w-0 flex-1 basis-36">
                      <p className="break-words">{item.description}</p>
                      <p className="text-xs text-secondary">{formatDate(item.date)}</p>
                    </div>
                    <span className={item.type === 'INCOME' ? 'text-brand-green' : 'text-brand-red'}>
                      {item.type === 'EXPENSE' ? '−' : '+'}{formatMoney(item.amount)}
                    </span>
                  </li>
                ))}
              </ul>
            </GlassCard>
            <GlassCard className="p-4 sm:p-6">
              <h2 className="mb-3 text-lg font-bold">Fixos e variáveis</h2>
              <dl className="space-y-2 text-sm">
                {([
                  ['Receitas fixas', summary.fixedIncome],
                  ['Receitas variáveis', summary.variableIncome],
                  ['Despesas fixas', summary.fixedExpenses],
                  ['Despesas variáveis', summary.variableExpenses],
                ]).map(([label, value]) => (
                  <div key={label} className="flex justify-between gap-3">
                    <dt className="text-secondary">{label}</dt>
                    <dd className="font-semibold">{formatMoney(value)}</dd>
                  </div>
                ))}
              </dl>
            </GlassCard>
          </div>
        </>
      )}
    </section>
  );
}
