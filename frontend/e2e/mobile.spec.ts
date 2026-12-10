import { expect, test } from '@playwright/test';

test.use({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true });

test('consulta de saldo e edição de ocorrência no celular', async ({ page }) => {
  await page.goto('/');
  await page.getByLabel('Usuário').fill('e2e-mobile');
  await page.getByLabel('Senha').fill('finpilot-e2e-local');
  await page.getByRole('button', { name: 'Entrar' }).click();
  await expect(page.getByText('Nenhum lançamento neste mês.')).toBeVisible();
  const currentMonth = await page.getByLabel('Mês', { exact: true }).inputValue();
  const nextMonth = new Date(currentMonth + '-01T00:00:00Z');
  nextMonth.setUTCMonth(nextMonth.getUTCMonth() + 1);
  const firstDate = nextMonth.toISOString().slice(0, 10);
  nextMonth.setUTCMonth(nextMonth.getUTCMonth() + 1);
  const lastDate = nextMonth.toISOString().slice(0, 10);

  await page.getByRole('button', { name: 'Nova transação' }).tap();
  await page.getByLabel('Descrição', { exact: true }).fill('Despesa do mês');
  await page.getByLabel('Valor (R$)', { exact: true }).fill('25');
  await page.getByRole('button', { name: 'Confirmar Lançamento' }).tap();
  await expect(page.getByText(/^-R\$\s*25,00$/)).toBeVisible();

  await page.getByRole('link', { name: 'Planejamento' }).tap();
  await expect(page.getByText(/Nenhum lançamento previsto no período/)).toBeVisible();
  await page.getByRole('button', { name: 'Nova transação' }).tap();
  await page.getByLabel('Descrição', { exact: true }).fill('Aluguel E2E');
  await page.getByLabel('Valor (R$)', { exact: true }).fill('100');
  await page.getByLabel('Data', { exact: true }).fill(firstDate);
  await page.getByLabel('Repetir mensalmente').check();
  await page.getByLabel('Repetir até', { exact: true }).fill(lastDate);
  await page.getByRole('button', { name: 'Confirmar Lançamento' }).tap();
  await expect(page.getByText(/^-R\$\s*100,00$/)).toHaveCount(2);

  await page.getByRole('link', { name: 'Gastos' }).tap();
  const first = page.getByRole('listitem').filter({
    hasText: firstDate.split('-').reverse().join('/'),
  });
  await first.getByRole('button', { name: 'Editar Aluguel E2E' }).tap();
  await page.getByLabel('Valor (R$)', { exact: true }).fill('120');
  await page.getByRole('button', { name: 'Salvar alterações' }).tap();
  await expect(first.getByText(/^R\$\s*120,00$/)).toBeVisible();
  await page.getByRole('link', { name: 'Planejamento' }).tap();
  await expect(page.getByText(/^-R\$\s*120,00$/)).toBeVisible();
  await expect(page.getByText(/^-R\$\s*100,00$/)).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(390);

  await page.getByRole('link', { name: 'Gastos' }).tap();
  await first.getByRole('button', { name: 'Editar Aluguel E2E' }).tap();
  await page.getByRole('button', { name: 'Gerenciar série' }).tap();
  await page.getByLabel('Novo valor por ocorrência (R$)').fill('150');
  await page.getByRole('button', { name: 'Revisar ocorrências' }).tap();
  await expect(page.getByText(/2 ocorrência\(s\) a partir de/)).toBeVisible();
  await page.getByRole('button', { name: 'Confirmar alteração da série' }).tap();
  await expect(page.getByRole('dialog')).toHaveCount(0);
  await page.getByRole('link', { name: 'Planejamento' }).tap();
  await expect(page.getByText(/^-R\$\s*150,00$/)).toHaveCount(2);

  await page.getByRole('link', { name: 'Gastos' }).tap();
  await first.getByRole('button', { name: 'Editar Aluguel E2E' }).tap();
  await page.getByRole('button', { name: 'Gerenciar série' }).tap();
  await page.getByLabel('A partir de', { exact: true }).fill(lastDate);
  await page.getByLabel('Ação na série').selectOption('cancel');
  await page.getByRole('button', { name: 'Revisar ocorrências' }).tap();
  await expect(page.getByText(/1 ocorrência\(s\) a partir de/)).toBeVisible();
  await page.getByRole('button', { name: 'Confirmar encerramento da série' }).tap();
  await expect(page.getByRole('dialog')).toHaveCount(0);
  await page.getByRole('link', { name: 'Planejamento' }).tap();
  await expect(page.getByText(/^-R\$\s*150,00$/)).toHaveCount(1);
});
