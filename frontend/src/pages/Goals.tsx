import { useEffect, useState, type FormEvent } from 'react';
import { Plus } from 'lucide-react';
import { formatMoney, patch, post, request } from '../api';
import { GlassCard } from '../components/ui/GlassCard';

interface Goal {
  id: string;
  name: string;
  target: string;
  current: string;
  remaining: string;
  progress: string;
}

const inputClass = 'mt-1 w-full rounded-xl border border-white/10 bg-background px-3 py-2';

export function Goals() {
  const [goals, setGoals] = useState<Goal[] | null>();
  const [attempt, setAttempt] = useState(0);
  const [editor, setEditor] = useState<Goal | 'new'>();

  useEffect(() => {
    const controller = new AbortController();
    request<Goal[]>('goals/', { signal: controller.signal })
      .then(setGoals)
      .catch(() => { if (!controller.signal.aborted) setGoals(null); });
    return () => controller.abort();
  }, [attempt]);

  function saveGoal(saved: Goal) {
    setGoals(existing => {
      const list = existing ?? [];
      return editor === 'new' ? [saved, ...list] : list.map(goal => goal.id === saved.id ? saved : goal);
    });
    setEditor(undefined);
  }

  return (
    <section className="space-y-6">
      <header className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-3xl font-bold">Minhas metas</h1>
        <button type="button" disabled={!goals || Boolean(editor)} className="glass-button-primary flex items-center gap-2 disabled:opacity-50"
          onClick={() => setEditor('new')}>
          <Plus size={20} /> Nova meta
        </button>
      </header>

      {goals === undefined && <p role="status">Carregando metas…</p>}
      {goals === null && <div>
        <p role="alert">Não foi possível carregar as metas.</p>
        <button type="button" className="glass-button mt-2" onClick={() => {
          setGoals(undefined);
          setAttempt(value => value + 1);
        }}>Tentar novamente</button>
      </div>}
      {editor && <GoalForm goal={editor === 'new' ? undefined : editor}
        onSave={saveGoal} onCancel={() => setEditor(undefined)} />}
      {goals?.length === 0 && !editor && <p className="text-secondary">Você ainda não tem metas cadastradas.</p>}

      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
        {goals?.map(goal => (
          <GlassCard key={goal.id} className="min-w-0 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="break-words text-lg font-bold [overflow-wrap:anywhere]">{goal.name}</h2>
              <button type="button" className="glass-button disabled:opacity-50" disabled={Boolean(editor)}
                aria-label={'Editar meta ' + goal.name} onClick={() => setEditor(goal)}>Editar</button>
            </div>
            <div className="flex flex-wrap items-baseline justify-between gap-2">
              <p>{formatMoney(goal.current)} <span className="text-secondary">de {formatMoney(goal.target)}</span></p>
              <p className="font-semibold">{Number(goal.progress).toLocaleString('pt-BR')}%</p>
            </div>
            <div role="progressbar" aria-label={'Progresso de ' + goal.name} aria-valuenow={Number(goal.progress)}
              className="h-2 overflow-hidden rounded-full bg-white/10">
              <div className="h-full rounded-full bg-brand-blue" style={{ width: goal.progress + '%' }} />
            </div>
            <p className="text-sm text-secondary">
              {goal.remaining === '0.00' ? 'Meta atingida' : 'Faltam ' + formatMoney(goal.remaining)}
            </p>
          </GlassCard>
        ))}
      </div>
    </section>
  );
}

function GoalForm({ goal, onSave, onCancel }: {
  goal?: Goal;
  onSave: (goal: Goal) => void;
  onCancel: () => void;
}) {
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const name = String(form.get('name')).trim();
    if (!name) {
      setError('Informe o nome da meta.');
      return;
    }
    const data = { name, target: form.get('target'), current: form.get('current') };
    setSaving(true);
    setError('');
    try {
      const saved = goal ? await patch<Goal>(`goals/${goal.id}/`, data) : await post<Goal>('goals/', data);
      onSave(saved);
    } catch (error) {
      setError(error instanceof Error ? error.message : 'Não foi possível salvar a meta.');
    } finally {
      setSaving(false);
    }
  }

  return (
    <GlassCard className="max-w-2xl">
      <h2 className="mb-4 text-lg font-semibold">{goal ? 'Editar meta' : 'Nova meta'}</h2>
      <form onSubmit={submit}>
        <fieldset disabled={saving} className="space-y-4">
          <label className="block">Nome da meta
            <input name="name" autoFocus required maxLength={120} defaultValue={goal?.name} className={inputClass} />
          </label>
          <div className="grid gap-4 sm:grid-cols-2">
            <label className="block">Valor-alvo (R$)
              <input name="target" type="number" required min="0.01" max="999999999999.99" step="0.01"
                defaultValue={goal?.target} className={inputClass} />
            </label>
            <label className="block">Valor acumulado (R$)
              <input name="current" type="number" required min="0" max="999999999999.99" step="0.01"
                defaultValue={goal?.current ?? '0.00'} className={inputClass} />
            </label>
          </div>
          {error && <p role="alert" className="text-brand-red">{error}</p>}
          <div className="flex flex-wrap gap-2">
            <button className="glass-button-primary">{saving ? 'Salvando…' : 'Salvar meta'}</button>
            <button className="glass-button" type="button" onClick={onCancel}>Cancelar</button>
          </div>
        </fieldset>
      </form>
    </GlassCard>
  );
}
