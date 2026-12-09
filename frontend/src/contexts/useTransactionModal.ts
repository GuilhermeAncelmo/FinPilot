import { createContext, useContext } from 'react';
import type { TransactionType } from '../api';

interface TransactionContextType {
  isOpen: boolean;
  type: TransactionType;
  openModal: (type?: TransactionType) => void;
  closeModal: () => void;
  refreshTrigger: number;
  triggerRefresh: () => void;
}

export const TransactionContext = createContext<TransactionContextType | undefined>(undefined);

export const useTransactionModal = () => {
  const context = useContext(TransactionContext);
  if (!context) {
    throw new Error('useTransactionModal must be used within a TransactionProvider');
  }
  return context;
};
