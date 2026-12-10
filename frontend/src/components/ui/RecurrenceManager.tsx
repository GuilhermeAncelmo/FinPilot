import { useState, type FormEvent } from 'react';
import { formatDate, formatMoney, post, request, today, type Transaction } from '../../api';
import { useTransactionModal } from '../../contexts/useTransactionModal';

export function RecurrenceManager({ transaction }: { transaction: Transaction }) {
  const { closeModal, triggerRefresh } = useTransactionModal();
  const [open, setOpen] = useState(false);
  const [fromDate, setFromDate] = useState(transaction.date < today() ? today() : transaction.date);
  const [action, setAction] = useState('update');
  const [amount, setAmount] = useState(transaction.amount);
  const [occurrences, setOccurrences] = useState<Transaction[] | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const path = `transactions/recurrences/${transaction.monthly_recurrence}/`;

  async function review(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError('');
    try {
      const data = await request<{ occurrences: Transaction[] }>(
        path + '?' + new URLSearchParams({ from_date: fromDate }),
      );
      setOccurrences(data.occurrences);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Falha ao consultar a série.');
    } finally {
      setBusy(false);
    }
  }

  async function confirm() {
    if (!occurrences?.length || busy) return;
    setBusy(true);
    setError('');
    try {
      await post(path, {
        from_date: fromDate, action, confirmed_ids: occurrences.map(item => item.id),
        ...(action === 'update' ? { amount } : {}),
      });
      triggerRefresh();
      closeModal();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Falha ao alterar a série.');
      setOccurrences(null);
    } finally {
      setBusy(false);
    }
  }

  if (!open) return (
    <button type="button" className="mt-4 min-h-11 w-full rounded-xl border border-white/10"
      onClick={() => setOpen(true)}>Gerenciar série</button>
  );

  return (
    <section className="mt-6 space-y-3 border-t border-white/10 pt-5" aria-label="Gerenciar série">
      <h4 className="font-bold">Ocorrências futuras</h4>
      {occurrences === null ? (
        <form onSubmit={review} className="space-y-3">
          <fieldset disabled={busy} className="space-y-3">
            <label className="block text-sm">A partir de
              <input type="date" required min={today()} value={fromDate}
                onChange={event => setFromDate(event.target.value)}
                className="mt-1 w-full rounded-xl bg-white/5 p-3 [color-scheme:dark]" />
            </label>
            <label className="block text-sm">Ação na série
              <select value={action} onChange={event => setAction(event.target.value)}
                className="mt-1 w-full rounded-xl bg-[#0B1220] p-3">
                <option value="update">Alterar valor</option>
                <option value="cancel">Encerrar a partir desta data</option>
              </select>
            </label>
            {action === 'update' && <label className="block text-sm">Novo valor por ocorrência (R$)
              <input type="number" required min="0.01" max="999999999999.99" step="0.01"
                value={amount} onChange={event => setAmount(event.target.value)}
                className="mt-1 w-full rounded-xl bg-white/5 p-3" />
            </label>}
            <button className="min-h-11 w-full rounded-xl bg-brand-blue font-bold">
              {busy ? 'Consultando…' : 'Revisar ocorrências'}
            </button>
          </fieldset>
        </form>
      ) : (
        <div className="space-y-3">
          <p>{occurrences.length} ocorrência(s) a partir de {formatDate(fromDate)}.</p>
          {action === 'update' ? (
            <p>Novo valor de {formatMoney(amount)} por ocorrência.</p>
          ) : <p>Ao confirmar, os lançamentos abaixo serão removidos.</p>}
          <ul className="max-h-40 overflow-y-auto text-sm">
            {occurrences.map(item => (
              <li key={item.id} className="flex flex-wrap justify-between gap-2 py-1">
                <span>{formatDate(item.date)} · {item.description}</span>
                <span>{formatMoney(item.amount)}</span>
              </li>
            ))}
          </ul>
          <button type="button" disabled={busy || !occurrences.length} onClick={confirm}
            className="min-h-11 w-full rounded-xl bg-brand-blue font-bold disabled:opacity-50">
            {busy ? 'Salvando…' : action === 'update' ? 'Confirmar alteração da série' : 'Confirmar encerramento da série'}
          </button>
          <button type="button" disabled={busy} onClick={() => setOccurrences(null)}
            className="min-h-11 w-full rounded-xl border border-white/10">Voltar</button>
        </div>
      )}
      {error && <p role="alert" className="text-brand-red">{error}</p>}
    </section>
  );
}
