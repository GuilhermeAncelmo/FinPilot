import { patch, post, remove, today, type Transaction, type TransactionInput, type TransactionType } from '../../api';
import React, { useRef, useState } from 'react';
import { motion } from 'framer-motion';
import { X, ArrowUpCircle, ArrowDownCircle } from 'lucide-react';
import { useTransactionModal } from '../../contexts/useTransactionModal';
import { RecurrenceManager } from './RecurrenceManager';

export const GlobalTransactionModal = () => {
  const { isOpen, type, transaction } = useTransactionModal();
  return isOpen ? <TransactionForm key={transaction?.id ?? 'new'} initialType={type} transaction={transaction} /> : null;
};

function TransactionForm({ initialType, transaction }: {
  initialType: TransactionType;
  transaction: Transaction | null;
}) {
  const { closeModal, triggerRefresh } = useTransactionModal();
  const [modalType, setModalType] = useState(transaction?.type ?? initialType);
  const [error, setError] = useState('');
  const [description, setDescription] = useState(transaction?.description ?? '');
  const [category, setCategory] = useState(transaction?.category ?? '');
  const [amount, setAmount] = useState(transaction?.amount ?? '');
  const [date, setDate] = useState(() => transaction?.date ?? today());
  const [isFixed, setIsFixed] = useState(transaction?.fixed ?? false);
  const [repeatMonthly, setRepeatMonthly] = useState(false);
  const [repeatUntil, setRepeatUntil] = useState('');
  const recurrenceRequestId = useRef<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [confirmDelete, setConfirmDelete] = useState(false);

  const deleteTransaction = async () => {
    if (!transaction || isSubmitting) return;
    setIsSubmitting(true);
    setError('');
    try {
      await remove(`transactions/${transaction.id}/`);
      triggerRefresh();
      closeModal();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Falha ao excluir lançamento.');
    } finally {
      setIsSubmitting(false);
    }
  };

  const saveTransaction = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!amount || !description || isSubmitting) return;

    setIsSubmitting(true);
    setError('');
    try {
      const fields = { description, category, amount, fixed: isFixed, date } satisfies Omit<TransactionInput, 'type'>;
      if (transaction) await patch(`transactions/${transaction.id}/`, fields);
      else if (repeatMonthly) {
        recurrenceRequestId.current ??= crypto.randomUUID();
        await post('transactions/recurrences/', {
          ...fields, type: modalType, repeat_until: repeatUntil, request_id: recurrenceRequestId.current,
        });
      } else await post('transactions/', { ...fields, type: modalType });
      triggerRefresh();
      closeModal();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Falha ao salvar lançamento.');
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className="fixed inset-0 z-[100] flex items-center justify-center p-4">
      <motion.div
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        exit={{ opacity: 0 }}
        onClick={isSubmitting ? undefined : closeModal}
        className="absolute inset-0 bg-black/60 backdrop-blur-sm"
      />
      <motion.div
        initial={{ opacity: 0, scale: 0.95, y: 20 }}
        animate={{ opacity: 1, scale: 1, y: 0 }}
        exit={{ opacity: 0, scale: 0.95, y: 20 }}
        role="dialog"
        aria-modal="true"
        aria-labelledby="transaction-title"
        className="relative max-h-[calc(100dvh-2rem)] w-full max-w-md overflow-y-auto bg-[#0B1220] border border-white/10 rounded-[32px] p-8 shadow-2xl"
      >
        <div className="absolute top-0 right-0 w-32 h-32 bg-brand-blue/10 rounded-full -mr-16 -mt-16 blur-2xl"></div>

        <div className="flex items-center justify-between mb-6 relative z-10">
          <h3 id="transaction-title" className="text-2xl font-bold">{transaction ? 'Editar lançamento' : 'Nova Transação'}</h3>
          <button aria-label="Fechar" disabled={isSubmitting} onClick={closeModal} className="text-secondary hover:text-white transition-colors">
             <X size={24} />
          </button>
        </div>

        {transaction ? (
          <p className="mb-4 text-sm text-secondary">{modalType === 'INCOME' ? 'Receita' : 'Despesa'}</p>
        ) : <div className="flex bg-white/5 rounded-xl p-1 mb-8 relative z-10">
          <button
            type="button"
            onClick={() => setModalType('INCOME')}
            className={`flex-1 py-2 text-sm font-bold rounded-lg transition-all flex items-center justify-center gap-2 ${modalType === 'INCOME' ? 'bg-[#10B981] text-white shadow-md' : 'text-secondary hover:text-white'}`}
          >
            <ArrowUpCircle size={16} /> Receita
          </button>
          <button
            type="button"
            onClick={() => setModalType('EXPENSE')}
            className={`flex-1 py-2 text-sm font-bold rounded-lg transition-all flex items-center justify-center gap-2 ${modalType === 'EXPENSE' ? 'bg-[#EF4444] text-white shadow-md' : 'text-secondary hover:text-white'}`}
          >
            <ArrowDownCircle size={16} /> Despesa
          </button>

        </div>}

        <form onSubmit={saveTransaction} className="space-y-6 relative z-10">
          <div className="space-y-2">
            <label htmlFor="transaction-description" className="text-xs text-secondary font-bold uppercase tracking-widest">Descrição</label>
            <input
              id="transaction-description"
              autoFocus
              type="text"
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              required maxLength={255} placeholder="Aluguel, salário…"
              className="w-full bg-white/5 border border-white/5 rounded-2xl px-6 py-4 text-white focus:outline-none focus:border-brand-blue/50 transition-all"
            />
          </div>
          <div className="space-y-2">
            <label htmlFor="transaction-amount" className="text-xs text-secondary font-bold uppercase tracking-widest">Valor (R$)</label>
            <input
              id="transaction-amount"
              type="number"
              required min="0.01" max="999999999999.99" step="0.01"
              value={amount}
              onChange={(e) => setAmount(e.target.value)}
              placeholder="0,00"
              className="w-full bg-white/5 border border-white/5 rounded-2xl px-6 py-4 text-white text-3xl font-bold focus:outline-none focus:border-brand-blue/50 transition-all"
            />
          </div>

          <label className="block text-sm text-secondary">Data
            <input type="date" required value={date} onChange={event => setDate(event.target.value)}
              className="mt-1 w-full rounded-xl bg-white/5 px-4 py-2 text-white [color-scheme:dark]" />
          </label>
          <label className="block text-sm text-secondary">Categoria (opcional)
            <input value={category} onChange={event => setCategory(event.target.value)} maxLength={100}
              className="mt-1 w-full rounded-xl bg-white/5 px-4 py-2 text-white" />
          </label>
            <div className="flex items-center gap-3">
              <input
                type="checkbox"
                id="fixed"
                checked={isFixed}
                onChange={(e) => setIsFixed(e.target.checked)}
                className="w-5 h-5 rounded border-white/10 bg-white/5 text-brand-blue focus:ring-0"
              />
              <label htmlFor="fixed" className="text-sm text-secondary cursor-pointer">Lançamento Fixo (Aluguel, Salário, etc)</label>
            </div>

          {!transaction && (
            <div className="space-y-3">
              <label className="flex min-h-11 items-center gap-3 text-sm text-secondary">
                <input type="checkbox" checked={repeatMonthly} onChange={event => setRepeatMonthly(event.target.checked)}
                  className="h-5 w-5 accent-brand-blue" />
                Repetir mensalmente
              </label>
              {repeatMonthly && (
                <div className="text-sm text-secondary">
                  <label className="block">Repetir até
                    <input type="date" required min={date} value={repeatUntil} aria-describedby="recurrence-date-hint"
                      onChange={event => setRepeatUntil(event.target.value)}
                      className="mt-1 w-full rounded-xl bg-white/5 px-4 py-2 text-white [color-scheme:dark]" />
                  </label>
                  <p id="recurrence-date-hint" className="mt-1">Usa o dia da primeira data ou o último dia dos meses mais curtos.</p>
                </div>
              )}
            </div>
          )}

          {error && <p role="alert">{error}</p>}
          <div className="pt-4">
            <button
              disabled={isSubmitting}
              className={`w-full py-4 rounded-2xl font-bold text-lg transition-all active:scale-95 shadow-xl ${
                modalType === 'INCOME' ? 'bg-[#10B981] text-white shadow-[#10B981]/20 hover:bg-[#10B981]/90' :
                'bg-[#EF4444] text-white shadow-[#EF4444]/20 hover:bg-[#EF4444]/90'
              }`}
            >
              {isSubmitting ? 'Salvando...' : transaction ? 'Salvar alterações' : 'Confirmar Lançamento'}
            </button>
          </div>
        </form>
        {transaction && (
          <div className="mt-4 space-y-3">
            {confirmDelete ? (
              <div className="rounded-xl border border-brand-red/40 p-4 space-y-3">
                <p>Excluir este lançamento? O saldo e os relatórios serão atualizados. Esta ação não pode ser desfeita.</p>
                {transaction.monthly_recurrence && <p>Somente esta ocorrência será excluída.</p>}
                <div className="flex flex-wrap gap-3">
                  <button type="button" disabled={isSubmitting} onClick={deleteTransaction}
                    className="min-h-11 flex-1 rounded-xl bg-brand-red px-4 font-bold disabled:opacity-50">
                    {isSubmitting ? 'Excluindo…' : 'Confirmar exclusão'}
                  </button>
                  <button type="button" disabled={isSubmitting} onClick={() => setConfirmDelete(false)}
                    className="min-h-11 flex-1 rounded-xl border border-white/10 px-4">Cancelar</button>
                </div>
              </div>
            ) : (
              <button type="button" disabled={isSubmitting} onClick={() => setConfirmDelete(true)}
                className="min-h-11 w-full rounded-xl border border-brand-red/40 text-brand-red">Excluir lançamento</button>
            )}
          </div>
        )}
        {transaction?.monthly_recurrence && <RecurrenceManager transaction={transaction} />}
      </motion.div>
    </div>
  );
}
