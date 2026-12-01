import { beforeEach, describe, expect, it } from 'vitest';
import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import App from '../../src/App';
import { clearDataCache } from '../../src/data/load';
import type { DirectTargets } from '../../src/data/schemas';
import { primaryComparison } from '../../src/lib/direct';
import { digitsFor, fmtUnits } from '../../src/lib/format';
import { installDataFetch, readData } from '../helpers/data';

const T = { timeout: 15000 };
const dt = readData<DirectTargets>('direct_targets');

/** "7.885 → 7.737 HR", computed from the data the same way the page formats it. */
function nativeRmse(id: string): string {
  const t = dt.targets.find((x) => x.id === id)!;
  const r = primaryComparison(dt, id, 'C vs A')!;
  const d = digitsFor([r.rmse_b, r.rmse_a]);
  return `${fmtUnits(r.rmse_b, d)} → ${fmtUnits(r.rmse_a, d)} ${t.unit}`;
}

async function openPage(hash: string) {
  window.location.hash = hash;
  render(<App />);
  await screen.findByRole('heading', { level: 1, name: 'Fantasy results: full research details' }, T);
  return screen.findByRole('heading', { level: 2, name: 'Categories at a glance' }, T);
}

beforeEach(() => {
  clearDataCache();
  installDataFetch();
});

describe('Fantasy Targets (Question 2)', () => {
  it('renders all four categories with their results in native units', async () => {
    await openPage('#/research/fantasy');
    const glance = screen.getByRole('heading', { level: 2, name: 'Categories at a glance' }).closest('section') as HTMLElement;
    const cards = glance.querySelectorAll('article[data-target]');
    expect([...cards].map((c) => c.getAttribute('data-target'))).toEqual(['hr', 'sb', 'era', 'whip']);
    for (const id of ['hr', 'sb', 'era', 'whip']) {
      const card = glance.querySelector(`article[data-target="${id}"]`) as HTMLElement;
      expect(within(card).getByText(nativeRmse(id))).toBeInTheDocument();
      expect(card.querySelector('[data-verdict]')).toHaveAttribute('data-verdict', primaryComparison(dt, id, 'C vs A')!.verdict);
    }
    // the plain-English answer comes first and is derived from the data
    expect(screen.getByText(/beat its category-history baseline for all four categories/)).toBeInTheDocument();
    expect(screen.getByText(/all 12 of its primary intervals include zero/)).toBeInTheDocument();
  });

  it('shows 2026 separately, labelled exploratory, with no p-value', async () => {
    await openPage('#/research/fantasy?target=era');
    const section = document.querySelector('section[data-exploratory="2026"]') as HTMLElement;
    expect(section).toBeTruthy();
    expect(within(section).getByRole('heading', { level: 3 })).toHaveTextContent(/2026 retrospective check.*Exploratory: no p-values/);
    const text = section.textContent ?? '';
    expect(text).toMatch(/no p-values/);
    expect(text).not.toMatch(/Holm|Benjamini|BH-adjusted|adjusted p|\bp\s*[=<]/i);
    // every 2026 row of this category is listed with its interval
    const rows = dt.retrospective_2026.filter((r) => r.target === 'era');
    expect(within(section).getAllByRole('row')).toHaveLength(rows.length + 1);
  });

  it('separates primary (Holm) results from secondary and exploratory ones', async () => {
    const user = userEvent.setup();
    await openPage('#/research/fantasy?target=whip');
    const primary = screen
      .getByRole('heading', { level: 3, name: /Primary comparisons \(registered; Holm-adjusted across all 12\)/ })
      .closest('section') as HTMLElement;
    expect(primary.querySelectorAll('[data-comparison]')).toHaveLength(3);
    expect(within(primary).getAllByText('Holm-adjusted p')).toHaveLength(3);
    const summary = screen.getByText(/Secondary, descriptive and sensitivity comparisons/);
    const details = summary.closest('details') as HTMLDetailsElement;
    expect(details.open).toBe(false);
    await user.click(summary);
    expect(details.open).toBe(true);
    expect(within(details).getByRole('columnheader', { name: 'BH-adjusted p' })).toBeInTheDocument();
    expect(within(details).getByText(/not confirmatory; no adjusted p-values/)).toBeInTheDocument();
  });

  it('keeps the selected category in the URL', async () => {
    const user = userEvent.setup();
    await openPage('#/research/fantasy?target=sb');
    expect(screen.getByRole('heading', { level: 2, name: 'Stolen bases (SB): direct-target evidence' })).toBeInTheDocument();
    expect(screen.getByRole('radio', { name: 'SB' })).toBeChecked();
    await user.click(screen.getByRole('radio', { name: 'ERA' }));
    expect(await screen.findByRole('heading', { level: 2, name: 'ERA: direct-target evidence' }, T)).toBeInTheDocument();
    expect(window.location.hash).toContain('target=era');
  });

  it('flags history-derivative metrics with a dagger and text, and links to the casebook and explorer', async () => {
    await openPage('#/research/fantasy?target=hr');
    const admitted = screen.getByRole('heading', { level: 3, name: 'Metrics admitted by window' }).closest('section') as HTMLElement;
    expect(within(admitted).getByText(/History-derivative: re-expresses the category's own history/)).toBeInTheDocument();
    expect(within(admitted).getAllByText('(history-derivative)').length).toBeGreaterThan(0);
    expect(screen.getByRole('link', { name: /Declared player cases for HR/ })).toHaveAttribute('href', '#/research/cases?q2t=hr');
    expect(screen.getByRole('link', { name: /HR evaluations in the Metric Explorer/ }).getAttribute('href')).toMatch(
      /^#\/research\/metric\?metric=\w+&target=hr$/,
    );
  });

  it('shows "not evaluated yet" for a registered category missing from the data, with no numbers', async () => {
    clearDataCache();
    installDataFetch({ 'direct_targets.json': { ...dt, targets: dt.targets.filter((t) => t.id !== 'whip') } });
    await openPage('#/research/fantasy?target=whip');
    const card = screen.getByRole('heading', { level: 2, name: 'WHIP' }).closest('article') as HTMLElement;
    expect(within(card).getByText('Not evaluated yet')).toBeInTheDocument();
    expect(card.textContent).not.toMatch(/\d\.\d/);
    const glance = screen.getByRole('heading', { level: 2, name: 'Categories at a glance' }).closest('section') as HTMLElement;
    expect(within(glance).getByRole('heading', { level: 3, name: 'WHIP' }).closest('article')).toHaveTextContent('Not evaluated yet');
  });
});
