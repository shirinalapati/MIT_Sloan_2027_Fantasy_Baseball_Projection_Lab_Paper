import AxeBuilder from '@axe-core/playwright';
import { expect, test, type Page } from '@playwright/test';

const PAGES = [
  ['home', '/#/'],
  ['explore (fantasy default)', '/#/explore'],
  ['explore (performance, evaluated)', '/#/explore?group=performance&target=baserunning_rv&metric=sprint_speed'],
  ['explore (not evaluated)', '/#/explore?group=performance&target=pitching_fip&metric=sprint_speed'],
  ['explore (fantasy, evaluated)', '/#/explore?group=fantasy&target=sb&metric=sprint_speed'],
  ['fantasy results (HR)', '/#/fantasy-results?category=hr'],
  ['fantasy results (WHIP)', '/#/fantasy-results?category=whip'],
  ['player stories', '/#/players'],
  ['player stories (extremes)', '/#/players?rule=worst'],
  ['how it works', '/#/how-it-works'],
  ['how fantasy baseball works', '/#/how-it-works/fantasy-baseball'],
  ['research: metric evidence', '/#/research/metric?metric=sprint_speed&target=baserunning_rv'],
  ['research: fantasy details', '/#/research/fantasy?target=whip'],
  ['research: models', '/#/research/models?target=pitching_fip'],
  ['research: all cases', '/#/research/cases?contrast=pitching_fip:stuff_plus'],
  ['research: earlier bridge', '/#/research/bridge?kind=target_forecast_added&target=fip&outcome=ERA'],
  ['technical documentation', '/#/how-it-works/technical'],
] as const;

async function audit(page: Page, name: string, report: string[]) {
  const results = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa']).analyze();
  for (const v of results.violations) {
    if (v.impact === 'serious' || v.impact === 'critical') {
      report.push(`${name}: [${v.impact}] ${v.id} — ${v.help} (${v.nodes.length} node(s)): ${v.nodes.slice(0, 3).map((n) => n.target.join(' ')).join(' | ')}`);
    }
  }
}

for (const scheme of ['light', 'dark'] as const) {
  test(`axe: no serious or critical WCAG A/AA violations, every disclosure open (${scheme})`, async ({ browser }) => {
    const context = await browser.newContext({ colorScheme: scheme, viewport: { width: 1280, height: 900 } });
    const page = await context.newPage();
    const report: string[] = [];
    for (const [name, url] of PAGES) {
      await page.goto(url);
      await expect(page.locator('h1')).toBeVisible();
      await page.waitForLoadState('networkidle');
      await audit(page, name, report);
      await page.evaluate(() => document.querySelectorAll('details').forEach((d) => (d.open = true)));
      await audit(page, `${name} (open)`, report);
    }
    expect(report, report.join('\n')).toEqual([]);
    await context.close();
  });
}

test('keyboard only: pick a target and a stat, open details, switch categories', async ({ page }) => {
  await page.goto('/#/explore?group=performance&target=hitting_woba&metric=ev');
  const card = page.locator('article.result-card');
  await expect(card).toHaveAttribute('data-status', 'evaluated');
  // the metric search: type, arrow, enter
  const box = page.getByRole('combobox', { name: /Statistic/ });
  await box.focus();
  await page.keyboard.press('ControlOrMeta+A');
  await page.keyboard.type('statcast sprint');
  await expect(page.getByRole('option', { name: /^Statcast sprint speed/ })).toHaveAttribute('aria-selected', 'true');
  await page.keyboard.press('Enter');
  await expect(card.locator('h2')).toContainText('Statcast sprint speed → wOBA');
  // target chips are buttons: Tab to one and press Space
  await page.getByRole('button', { name: 'Baserunning', exact: true }).focus();
  await page.keyboard.press('Space');
  await expect(card.locator('h2')).toContainText('Statcast sprint speed → Baserunning value');
  // a disclosure opens with Enter
  const summary = card.getByText('How reliable was it?');
  await summary.focus();
  await page.keyboard.press('Enter');
  await expect(card.locator('details').filter({ hasText: 'How reliable was it?' })).toHaveAttribute('open', '');
  // focus is visible
  const outline = await page.evaluate(() => getComputedStyle(document.activeElement as Element).outlineStyle);
  expect(outline).not.toBe('none');
  // category cards respond to the keyboard
  await page.goto('/#/fantasy-results');
  await page.getByRole('button', { name: /^ERA/ }).focus();
  await page.keyboard.press('Enter');
  await expect(page).toHaveURL(/category=era/);
});
