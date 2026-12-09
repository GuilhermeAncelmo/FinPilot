import { useState } from 'react';
import { formatMoney, today, type DashboardData } from '../api';
import { GlassCard } from '../components/ui/GlassCard';
import { useFinanceData } from '../useFinanceData';

export function PurchaseSimulator() {
  const month = today().slice(0, 7);
  const data = useFinanceData<DashboardData>('dashboard/?month=' + month);
  const [price, setPrice] = useState('');
  const [cost, setCost] = useState<number>();
  return <section className="max-w-2xl space-y-5">
    <h1 className="text-3xl font-bold">Simulador de Compra</h1>
    <p className="text-secondary">Impacto de uma compra à vista no resultado de {month}.</p>
    {data === undefined && <p role="status">Carregando lançamentos…</p>}
    {data === null && <p role="alert">Não foi possível carregar os lançamentos.</p>}
    {data && (data.recentTransactions.length === 0
      ? <p>Nenhum lançamento neste mês. Registre uma receita ou despesa para simular.</p>
      : <GlassCard><form className="space-y-4" onSubmit={event => {
        event.preventDefault();
        setCost(Math.round(Number(price) * 100));
      }}>
        <label className="block">Preço da compra (R$)
          <input required type="number" min="0.01" max="999999999999.99" step="0.01" value={price}
            onChange={event => { setPrice(event.target.value); setCost(undefined); }}
            className="mt-2 block w-full rounded-xl bg-background px-4 py-3" />
        </label>
        <button className="glass-button-primary">Simular impacto</button>
      </form>
      {cost !== undefined && <dl aria-live="polite" className="mt-6 space-y-2">
        <dt>Resultado antes da compra</dt><dd>{formatMoney(data.summary.balance)}</dd>
        <dt>Resultado após a compra</dt><dd>{formatMoney(((Math.round(Number(data.summary.balance) * 100) - cost) / 100).toFixed(2))}</dd>
      </dl>}</GlassCard>)}
  </section>;
}
