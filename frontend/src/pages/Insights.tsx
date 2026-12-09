import { formatMoney } from '../api';
import { GlassCard } from '../components/ui/GlassCard';
import { useFinanceData } from '../useFinanceData';

interface Comparison {
  previousMonth: string;
  latestMonth: string;
  categories: { category: string; previous: string; latest: string; difference: string }[];
}

export function Insights() {
  const data = useFinanceData<Comparison>('insights/expenses/');
  return <section className="space-y-5">
    <h1 className="text-3xl font-bold">Despesas por categoria</h1>
    {data === undefined && <p role="status">Carregando despesas…</p>}
    {data === null && <p role="alert">Não foi possível carregar as despesas.</p>}
    {data && <GlassCard>
      <h2 className="mb-4 font-semibold">Comparação entre {data.previousMonth} e {data.latestMonth}</h2>
      {data.categories.length === 0 ? <p>Nenhuma despesa registrada nesses dois meses.</p> :
        <div className="overflow-x-auto"><table className="w-full text-left">
          <thead><tr>{['Categoria', data.previousMonth, data.latestMonth, 'Variação'].map(title =>
            <th key={title} className="p-2">{title}</th>)}</tr></thead>
          <tbody>{data.categories.map(row => <tr key={row.category}>
            <th scope="row" className="p-2">{row.category || 'Sem categoria'}</th>
            <td className="p-2">{formatMoney(row.previous)}</td>
            <td className="p-2">{formatMoney(row.latest)}</td>
            <td className="p-2">{formatMoney(row.difference)}{Number(row.previous) > 0 &&
              ' (' + (Number(row.difference) / Number(row.previous)).toLocaleString('pt-BR', { style: 'percent', maximumFractionDigits: 1 }) + ')'}</td>
          </tr>)}</tbody>
        </table></div>}
    </GlassCard>}
  </section>;
}
