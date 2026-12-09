import { useEffect, useState, type FormEvent, type ReactNode } from 'react';
import { ApiError, post, request, type Session } from '../api';

export function SessionGate({ children }: {
  children: (session: Session, signOut: () => Promise<void>) => ReactNode;
}) {
  const [session, setSession] = useState<Session | null>();
  const [initialError, setInitialError] = useState(false);
  const [attempt, setAttempt] = useState(0);
  const [formError, setFormError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    const controller = new AbortController();
    request<Session>('auth/me/', { signal: controller.signal })
      .then(setSession)
      .catch((error: unknown) => {
        if (controller.signal.aborted) return;
        if (error instanceof ApiError && error.status === 403) setSession(null);
        else setInitialError(true);
      });
    return () => controller.abort();
  }, [attempt]);

  async function signIn(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const fields = new FormData(event.currentTarget);
    setFormError('');
    setSubmitting(true);
    try {
      await post('auth/login/', {
        username: fields.get('username'),
        password: fields.get('password'),
      });
      setSession(await request<Session>('auth/me/'));
    } catch (error) {
      setFormError(error instanceof ApiError ? error.message : 'Não foi possível entrar.');
    } finally {
      setSubmitting(false);
    }
  }

  async function signOut() {
    await post('auth/logout/');
    setSession(null);
  }

  if (session) return children(session, signOut);

  return (
    <main className="min-h-dvh grid place-items-center px-4 py-8">
      <section className="glass-card w-full max-w-sm p-6 sm:p-8">
        <h1 className="mb-6 text-2xl font-bold">FinPilot</h1>
        {initialError ? (
          <>
            <p role="alert" className="mb-4 text-secondary">Não foi possível conectar à API.</p>
            <button className="glass-button-primary w-full" onClick={() => {
              setInitialError(false);
              setAttempt((value) => value + 1);
            }}>Tentar novamente</button>
          </>
        ) : session === undefined ? (
          <p role="status" className="text-secondary">Verificando sessão…</p>
        ) : (
          <form onSubmit={signIn} className="space-y-4">
            <label className="block">
              Usuário
              <input name="username" autoComplete="username" required
                className="mt-1 w-full rounded-xl border border-white/10 bg-background px-3 py-2" />
            </label>
            <label className="block">
              Senha
              <input name="password" type="password" autoComplete="current-password" required
                className="mt-1 w-full rounded-xl border border-white/10 bg-background px-3 py-2" />
            </label>
            {formError && <p role="alert" className="text-brand-red">{formError}</p>}
            <button disabled={submitting} className="glass-button-primary w-full">
              {submitting ? 'Entrando…' : 'Entrar'}
            </button>
          </form>
        )}
      </section>
    </main>
  );
}
