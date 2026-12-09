import { useState, type ReactNode } from 'react';
import type { Transaction, TransactionType } from '../api';
import { TransactionContext } from './useTransactionModal';

export const TransactionProvider = ({ children }: { children: ReactNode }) => {
  const [isOpen, setIsOpen] = useState(false);
  const [type, setType] = useState<TransactionType>('EXPENSE');
  const [transaction, setTransaction] = useState<Transaction | null>(null);
  const [refreshTrigger, setRefreshTrigger] = useState(0);

  const openModal = (newType?: TransactionType) => {
    if (newType) setType(newType);
    setTransaction(null);
    setIsOpen(true);
  };

  const editTransaction = (item: Transaction) => {
    setTransaction(item);
    setIsOpen(true);
  };

  const closeModal = () => {
    setIsOpen(false);
    setTransaction(null);
  };
  const triggerRefresh = () => setRefreshTrigger(prev => prev + 1);

  return (
    <TransactionContext.Provider value={{
      isOpen, type, transaction, openModal, editTransaction, closeModal, refreshTrigger, triggerRefresh,
    }}>
      {children}
    </TransactionContext.Provider>
  );
};
