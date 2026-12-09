import { expect, test } from '@playwright/test';

test('saldo mensal, compra à vista e isolamento entre contas', async ({ page }) => {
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
  await page.getByRole('button', { name: 'Sair' }).click();
  await login('e2e-other');
  await expect(page.getByText(/Nenhum lançamento neste mês/)).toBeVisible();
  await page.goto('/');
  await expect(page.getByText('Nenhum lançamento neste mês.')).toBeVisible();
  await expect(page.getByText(/^E2E /)).toHaveCount(0);
});
