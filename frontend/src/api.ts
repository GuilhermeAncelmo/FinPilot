export type TransactionType = 'INCOME' | 'EXPENSE';

export interface TransactionInput {
  description: string;
  amount: string;
  date: string;
  type: TransactionType;
  fixed: boolean;
  category?: string;
}

export interface Transaction extends TransactionInput {
  id: string;
  category: string;
  monthly_recurrence: number | null;
}

export interface TransactionPage {
  count: number;
  next: string | null;
  previous: string | null;
  results: Transaction[];
}

export interface DashboardData {
  month: string;
  summary: {
    balance: string;
    totalIncome: string;
    totalExpenses: string;
    fixedIncome: string;
    variableIncome: string;
    fixedExpenses: string;
    variableExpenses: string;
  };
  chartData: { month: string; income: string; expenses: string }[];
  recentTransactions: Transaction[];
}

export interface Session {
  id: number;
  username: string;
}

export class ApiError extends Error {
  readonly status: number;

  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

export async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`/api/v1/${path}`, init);
  if (!response.ok) {
    const payload = await response.json().catch(() => null);
    throw new ApiError(response.status, payload?.detail ?? 'Não foi possível concluir a solicitação.');
  }
  return response.status === 204 ? undefined as T : response.json();
}

export function post<T>(path: string, data: object = {}): Promise<T> {
  return writeJson<T>('POST', path, data);
}

export function patch<T>(path: string, data: object): Promise<T> {
  return writeJson<T>('PATCH', path, data);
}

export function remove(path: string): Promise<void> {
  return writeJson<void>('DELETE', path);
}

async function writeJson<T>(method: 'POST' | 'PATCH' | 'DELETE', path: string, data?: object): Promise<T> {
  const { csrfToken } = await request<{ csrfToken: string }>('auth/csrf/');
  return request<T>(path, {
    method,
    headers: { 'Content-Type': 'application/json', 'X-CSRFToken': csrfToken },
    ...(data === undefined ? {} : { body: JSON.stringify(data) }),
  });
}

const currency = new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL' });

export function formatMoney(amount: string) {
  return currency.format(amount as `${number}`);
}

export function formatDate(date: string) {
  return date.split('-').reverse().join('/');
}

export function today() {
  const date = new Date();
  return [
    date.getFullYear(),
    String(date.getMonth() + 1).padStart(2, '0'),
    String(date.getDate()).padStart(2, '0'),
  ].join('-');
}
