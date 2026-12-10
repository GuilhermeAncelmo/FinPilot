import { formatMoney } from '../api';
import { GlassCard } from '../components/ui/GlassCard';
import { useFinanceData } from '../useFinanceData';

interface PlannerData {
  months: { month: string; income: string; expenses: string; balance: string }[];
}

const monthLabel = new Intl.DateTimeFormat('pt-BR', {
  month: 'long', year: 'numeric', timeZone: 'UTC',
});

export const FuturePlanner = () => {
  const data = useFinanceData<PlannerData>('planner/');

  return (
    <div className="space-y-6">
      <header>
        <h2 className="text-3xl font-bold">Planejamento</h2>
        <p className="mt-1 text-secondary">
          Receitas e despesas já cadastradas para os próximos quatro meses completos.
        </p>
      </header>

      {data === undefined && <p role="status">Carregando planejamento…</p>}
      {data === null && <p role="alert">Não foi possível carregar o planejamento.</p>}
      {data?.months.length === 0 && (
        <p className="text-secondary">
          Nenhum lançamento previsto no período. Use “Nova transação” e informe uma data no período para começar.
        </p>
      )}

      {data && data.months.length > 0 && (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
          {data.months.map(month => (
            <GlassCard key={month.month} className={month.balance.startsWith('-') ? 'border-brand-red/30' : ''}>
              <h3 className="mb-4 text-lg font-bold first-letter:uppercase">
                {monthLabel.format(new Date(month.month + '-01T00:00:00Z'))}
              </h3>
              <dl className="space-y-3 text-sm">
                <div className="flex flex-wrap justify-between gap-x-2">
                  <dt className="text-secondary">Receitas</dt>
                  <dd className="text-brand-green">{formatMoney(month.income)}</dd>
                </div>
                <div className="flex flex-wrap justify-between gap-x-2">
                  <dt className="text-secondary">Despesas</dt>
                  <dd className="text-brand-red">{formatMoney(month.expenses)}</dd>
                </div>
                <div className="flex flex-wrap justify-between gap-x-2 border-t border-border pt-3 font-bold">
                  <dt>Resultado previsto</dt>
                  <dd className={month.balance.startsWith('-') ? 'text-brand-red' : ''}>
                    {formatMoney(month.balance)}
                  </dd>
                </div>
              </dl>
            </GlassCard>
          ))}
        </div>
      )}
    </div>
  );
};
