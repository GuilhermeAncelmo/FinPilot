import { useEffect, useState } from 'react';
import { request } from './api';
import { useTransactionModal } from './contexts/useTransactionModal';

export function useFinanceData<T>(path: string) {
  const { refreshTrigger } = useTransactionModal();
  const key = path + ':' + refreshTrigger;
  const [result, setResult] = useState<{ key: string; data: T | null }>();
  useEffect(() => {
    const controller = new AbortController();
    request<T>(path, { signal: controller.signal })
      .then(data => setResult({ key, data }))
      .catch(() => {
        if (!controller.signal.aborted) setResult({ key, data: null });
      });
    return () => controller.abort();
  }, [path, key]);
  return result?.key === key ? result.data : undefined;
}
