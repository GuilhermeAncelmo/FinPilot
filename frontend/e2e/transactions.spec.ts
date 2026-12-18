import { expect, test } from '@playwright/test';

test('saldo mensal, compra à vista, edição e isolamento entre contas', async ({ page }) => {
  async function login(username: string) {
    await page.getByLabel('Usuário').fill(username);
    await page.getByLabel('Senha').fill('finpilot-e2e-local');
    const response = page.waitForResponse(r => r.url().endsWith('/auth/login/'));
    await page.getByRole('button', { name: 'Entrar' }).click();
    expect((await response).status()).toBe(200);
  }

  await page.goto('/');
  await login('e2e-owner');
  for (const [type, amount] of [['Receita', '100'], ['Despesa', '30']]) {
    await page.getByRole('button', { name: 'Nova transação' }).click();
    await page.getByRole('button', { name: type, exact: true }).click();
    await page.getByPlaceholder('Aluguel, salário…').fill('E2E ' + type);
    await page.getByPlaceholder('0,00').fill(amount);
    await page.getByRole('button', { name: 'Confirmar Lançamento' }).click();
    await expect(page.getByText('E2E ' + type, { exact: true })).toBeVisible();
  }
  await expect(page.getByText(/^R\$\s*70,00$/)).toBeVisible();
  await page.goto('/simulator');
  await page.getByLabel('Preço da compra').fill('90');
  await page.getByRole('button', { name: 'Simular impacto' }).click();
  await expect(page.getByText(/^-R\$\s*20,00$/)).toBeVisible();

  await page.goto('/');
  const monthInput = page.getByLabel('Mês', { exact: true });
  const currentMonth = await monthInput.inputValue();
  const previousMonth = new Date(currentMonth + '-01T00:00:00Z');
  previousMonth.setUTCMonth(previousMonth.getUTCMonth() - 1);
  await monthInput.fill(previousMonth.toISOString().slice(0, 7));
  await expect(page.getByText('Nenhum lançamento neste mês.')).toBeVisible();
  await monthInput.fill(currentMonth);
  await expect(page.getByText('E2E Receita', { exact: true })).toBeVisible();

  await page.route(/\/api\/v1\/transactions\/\?/, async route => {
    const url = new URL(route.request().url());
    url.searchParams.set('page_size', '1');
    await route.continue({ url: url.href });
  });
  await page.goto('/rendas');
  await expect(page.getByText('E2E Receita', { exact: true })).toBeVisible();
  await page.getByRole('button', { name: 'Nova renda' }).click();
  await page.getByPlaceholder('Aluguel, salário…').fill('E2E Outra receita');
  await page.getByPlaceholder('0,00').fill('10');
  await page.getByRole('button', { name: 'Confirmar Lançamento' }).click();
  await expect(page.getByRole('button', { name: 'Próxima' })).toBeEnabled();
  await page.getByRole('button', { name: 'Próxima' }).click();
  await expect(page.getByText('Página 2', { exact: true })).toBeVisible();
  await page.getByRole('button', { name: 'Anterior' }).click();
  await expect(page.getByText('Página 1', { exact: true })).toBeVisible();

  await page.goto('/gastos');
  await page.getByRole('button', { name: 'Editar E2E Despesa' }).click();
  const editor = page.getByRole('dialog', { name: 'Editar lançamento' });
  await expect(editor.getByLabel('Valor (R$)', { exact: true })).toHaveValue('30.00');
  await editor.getByLabel('Valor (R$)', { exact: true }).fill('40');
  await editor.getByLabel('Categoria (opcional)', { exact: true }).fill('Mercado');
  await editor.getByRole('button', { name: 'Salvar alterações' }).click();
  await expect(page.getByText(/Variável · Mercado/)).toBeVisible();
  await page.goto('/');
  await expect(page.getByText(/^R\$\s*70,00$/)).toBeVisible();
  await expect(page.getByRole('heading', { name: /^R\$\s*40,00$/ })).toBeVisible();

  await page.goto('/goals');
  await page.getByRole('button', { name: 'Nova meta' }).click();
  await page.getByLabel('Nome da meta').fill('Reserva E2E');
  await page.getByLabel('Valor-alvo (R$)').fill('100');
  await page.getByLabel('Valor acumulado (R$)').fill('25');
  await page.getByRole('button', { name: 'Salvar meta' }).click();
  const progress = page.getByRole('progressbar', { name: 'Progresso de Reserva E2E' });
  await expect(progress).toHaveAttribute('aria-valuenow', '25');
  await page.getByRole('button', { name: 'Editar meta Reserva E2E' }).click();
  await page.getByLabel('Valor acumulado (R$)').fill('100');
  await page.getByRole('button', { name: 'Salvar meta' }).click();
  await expect(page.getByText('Meta atingida')).toBeVisible();
  await page.reload();
  await expect(progress).toHaveAttribute('aria-valuenow', '100');

  await page.getByRole('link', { name: 'Planejamento' }).click();
  await expect(page.getByText(/Nenhum lançamento previsto no período/)).toBeVisible();
  const nextMonth = new Date(currentMonth + '-01T00:00:00Z');
  nextMonth.setUTCMonth(nextMonth.getUTCMonth() + 1);
  await page.getByRole('button', { name: 'Nova transação' }).click();
  await page.getByLabel('Descrição', { exact: true }).fill('E2E Despesa futura');
  await page.getByLabel('Valor (R$)', { exact: true }).fill('75');
  await page.getByLabel('Data', { exact: true }).fill(nextMonth.toISOString().slice(0, 10));
  await page.getByRole('button', { name: 'Confirmar Lançamento' }).click();
  await expect(page.getByText(/^-R\$\s*75,00$/)).toBeVisible();

  await page.getByRole('button', { name: 'Sair' }).click();
  await login('e2e-other');
  await expect(page.getByText(/Nenhum lançamento previsto no período/)).toBeVisible();
  await page.getByRole('link', { name: 'Metas' }).click();
  await expect(page.getByText('Você ainda não tem metas cadastradas.')).toBeVisible();
  await page.goto('/');
  await expect(page.getByText('Nenhum lançamento neste mês.')).toBeVisible();
  await expect(page.getByText(/^E2E /)).toHaveCount(0);

  await page.getByRole('button', { name: 'Sair' }).click();
  await login('e2e-owner');
  await page.goto('/gastos');
  await page.getByRole('button', { name: 'Editar E2E Despesa' }).click();
  await page.getByRole('button', { name: 'Excluir lançamento' }).click();
  await expect(page.getByText('Somente esta ocorrência será excluída.')).toHaveCount(0);
  const refreshedExpenses = page.waitForResponse(r => r.request().method() === 'GET' && r.url().includes('/api/v1/transactions/?'));
  await page.getByRole('button', { name: 'Confirmar exclusão' }).click();
  const expensesResponse = await refreshedExpenses;
  expect(expensesResponse.status()).toBe(200);
  expect((await expensesResponse.json()).results).not.toContainEqual(expect.objectContaining({ description: 'E2E Despesa' }));
  await expect(page.getByText('E2E Despesa', { exact: true })).toHaveCount(0);
  await page.goto('/');
  await expect(page.getByText('E2E Despesa', { exact: true })).toHaveCount(0);
});
