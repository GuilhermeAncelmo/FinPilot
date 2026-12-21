import { useEffect, useState, type FormEvent, type ReactNode } from 'react';
import { post, request, type Session } from '../api';
import { authClient } from '../neonAuth';

async function openDjangoSession(): Promise<Session> {
  const { data, error } = await authClient.token();
  if (error || !data?.token) throw new Error('Não foi possível validar a sessão Neon.');
  return request<Session>('auth/neon-session/', {
    method: 'POST',
    headers: { Authorization: `Bearer ${data.token}` },
  });
}

export function SessionGate({ children }: {
  children: (session: Session, signOut: () => Promise<void>) => ReactNode;
}) {
  const [session, setSession] = useState<Session | null>();
  const [initialError, setInitialError] = useState(false);
  const [attempt, setAttempt] = useState(0);
  const [formError, setFormError] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [mode, setMode] = useState<'sign-in' | 'sign-up'>('sign-in');

  useEffect(() => {
    let active = true;
    async function refresh() {
      try {
        const { data, error } = await authClient.getSession();
        if (error) throw error;
        const current = data?.user ? await openDjangoSession() : null;
        if (active) setSession(current);
      } catch {
        if (active) setInitialError(true);
      }
    }
    void refresh();
    const timer = window.setInterval(() => { void refresh(); }, 10 * 60 * 1000);
    const onVisibility = () => {
      if (document.visibilityState === 'visible') void refresh();
    };
    document.addEventListener('visibilitychange', onVisibility);
    return () => {
      active = false;
      window.clearInterval(timer);
      document.removeEventListener('visibilitychange', onVisibility);
    };
  }, [attempt]);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const fields = new FormData(event.currentTarget);
    const email = String(fields.get('email') || '');
    const password = String(fields.get('password') || '');
    setFormError('');
    setSubmitting(true);
    try {
      const result = mode === 'sign-up'
        ? await authClient.signUp.email({ name: String(fields.get('name') || ''), email, password })
        : await authClient.signIn.email({ email, password });
      if (result.error) throw new Error(result.error.message || 'Falha na autenticação.');
      setSession(await openDjangoSession());
    } catch (error) {
      setFormError(error instanceof Error ? error.message : 'Não foi possível entrar.');
    } finally {
      setSubmitting(false);
    }
  }

  async function signOut() {
    const { error } = await authClient.signOut();
    if (error) throw new Error(error.message || 'Não foi possível sair.');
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
            <p role="alert" className="mb-4 text-secondary">Não foi possível conectar ao Neon Auth ou à API.</p>
            <button className="glass-button-primary w-full" onClick={() => {
              setInitialError(false);
              setAttempt((value) => value + 1);
            }}>Tentar novamente</button>
          </>
        ) : session === undefined ? (
          <p role="status" className="text-secondary">Verificando sessão…</p>
        ) : (
          <>
            <form onSubmit={submit} className="space-y-4">
              {mode === 'sign-up' && <label className="block">
                Nome
                <input name="name" autoComplete="name" required
                  className="mt-1 w-full rounded-xl border border-white/10 bg-background px-3 py-2" />
              </label>}
              <label className="block">
                E-mail
                <input name="email" type="email" autoComplete="email" required
                  className="mt-1 w-full rounded-xl border border-white/10 bg-background px-3 py-2" />
              </label>
              <label className="block">
                Senha
                <input name="password" type="password" minLength={8}
                  autoComplete={mode === 'sign-up' ? 'new-password' : 'current-password'} required
                  className="mt-1 w-full rounded-xl border border-white/10 bg-background px-3 py-2" />
              </label>
              {formError && <p role="alert" className="text-brand-red">{formError}</p>}
              <button disabled={submitting} className="glass-button-primary w-full">
                {submitting ? 'Aguarde…' : mode === 'sign-up' ? 'Criar conta' : 'Entrar'}
              </button>
            </form>
            <button type="button" className="mt-4 text-sm text-secondary" onClick={() => {
              setFormError('');
              setMode(mode === 'sign-in' ? 'sign-up' : 'sign-in');
            }}>
              {mode === 'sign-in' ? 'Criar conta' : 'Já tenho conta'}
            </button>
          </>
        )}
      </section>
    </main>
  );
}
