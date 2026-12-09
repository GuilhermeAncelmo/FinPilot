import { useEffect, useState } from 'react';
import { Plus } from 'lucide-react';
import { formatDate, formatMoney, request, type TransactionPage, type TransactionType } from '../api';
import { GlassCard } from '../components/ui/GlassCard';
import { useTransactionModal } from '../contexts/useTransactionModal';

export function TransactionList({ type }: { type: TransactionType }) {
  const [page, setPage] = useState(1);
  const [result, setResult] = useState<{ key: string; data: TransactionPage | null }>();
  const { openModal, refreshTrigger } = useTransactionModal();
  const income = type === 'INCOME';
  const key = [type, page, refreshTrigger].join(':');
  const current = result?.key === key ? result : undefined;

  useEffect(() => {
    const controller = new AbortController();
    request<TransactionPage>('transactions/?' + new URLSearchParams({ type, page: String(page) }), {
      signal: controller.signal,
    })
      .then((data) => setResult({ key, data }))
      .catch(() => {
        if (!controller.signal.aborted) setResult({ key, data: null });
      });
    return () => controller.abort();
  }, [key, page, type]);

  return (
    <section className="space-y-5">
      <header className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-2xl font-bold sm:text-3xl">{income ? 'Minhas rendas' : 'Meus gastos'}</h1>
        <button onClick={() => openModal(type)} className="glass-button-primary">
          <Plus size={18} /> {income ? 'Nova renda' : 'Novo gasto'}
        </button>
      </header>

      <GlassCard className="p-4 sm:p-6">
        {!current ? <p role="status" className="text-secondary">Carregando lançamentos…</p> :
          !current.data ? <p role="alert" className="text-brand-red">Não foi possível carregar os lançamentos.</p> :
          current.data.results.length === 0 ? <p className="text-secondary">Nenhum lançamento registrado.</p> : (
          <>
            <ul className="divide-y divide-white/5">
              {current.data.results.map((item) => (
                <li key={item.id} className="flex flex-wrap items-center justify-between gap-x-4 gap-y-1 py-3">
                  <div className="min-w-0 flex-1 basis-36">
                    <p className="break-words font-medium">{item.description}</p>
                    <p className="text-xs text-secondary">
                      {formatDate(item.date)} · {item.fixed ? 'Fixo' : 'Variável'}
                      {item.category && (' · ' + item.category)}
                    </p>
                  </div>
                  <span className={'shrink-0 font-bold ' + (income ? 'text-brand-green' : 'text-brand-red')}>
                    {formatMoney(item.amount)}
                  </span>
                </li>
              ))}
            </ul>
            {(current.data.previous || current.data.next) && (
              <nav aria-label="Páginas de lançamentos" className="mt-4 flex flex-wrap items-center justify-between gap-2 text-sm">
                <button className="glass-button" disabled={!current.data.previous} onClick={() => setPage(page - 1)}>Anterior</button>
                <span>Página {page}</span>
                <button className="glass-button" disabled={!current.data.next} onClick={() => setPage(page + 1)}>Próxima</button>
              </nav>
            )}
          </>
        )}
      </GlassCard>
    </section>
  );
}
