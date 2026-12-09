import { useState, type ReactNode } from 'react';
import type { TransactionType } from '../api';
import { TransactionContext } from './useTransactionModal';

export const TransactionProvider = ({ children }: { children: ReactNode }) => {
  const [isOpen, setIsOpen] = useState(false);
  const [type, setType] = useState<TransactionType>('EXPENSE');
  const [refreshTrigger, setRefreshTrigger] = useState(0);

  const openModal = (newType?: TransactionType) => {
    if (newType) setType(newType);
    setIsOpen(true);
  };

  const closeModal = () => setIsOpen(false);
  const triggerRefresh = () => setRefreshTrigger(prev => prev + 1);

  return (
    <TransactionContext.Provider value={{ isOpen, type, openModal, closeModal, refreshTrigger, triggerRefresh }}>
      {children}
    </TransactionContext.Provider>
  );
};
