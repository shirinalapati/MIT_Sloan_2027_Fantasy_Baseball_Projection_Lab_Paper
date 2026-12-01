import { beforeEach, describe, expect, it } from 'vitest';
import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import App from '../../src/App';
import { clearDataCache } from '../../src/data/load';
import { installDataFetch } from '../helpers/data';

const T = { timeout: 15000 };

beforeEach(() => {
  clearDataCache();
  installDataFetch();
});

async function card() {
  const h = await screen.findByRole('heading', { level: 2, name: /→/ }, T);
  return h.closest('article') as HTMLElement;
}

describe('Fantasy Linkage Explorer', () => {
  it('FIP forecast → ERA (primary linkage) adds information; wOBA → HR shows a null as prominently', async () => {
    window.location.hash = '#/fantasy?kind=target_forecast_added&target=fip&outcome=ERA';
    const user = userEvent.setup();
    render(<App />);
    let c = await card();
    expect(within(c).getByRole('heading', { level: 2 })).toHaveTextContent('FIP forecast → Earned run average (ERA)');
    expect(c.querySelector('.card-head [data-verdict]')).toHaveAttribute('data-verdict', 'adds information');
    expect(within(c).getAllByText('−1.17%').length).toBeGreaterThan(0);
    expect(within(c).getByText(/Primary pre-specified linkage/)).toBeInTheDocument();
    expect(within(c).getByText(/association only/i, { selector: 'strong' })).toBeInTheDocument();
    expect(within(c).getByText(/2026 \(exploratory\): one season/)).toBeInTheDocument();

    await user.click(screen.getByRole('radio', { name: 'wOBA' }));
    await user.click(screen.getByRole('radio', { name: 'HR' }));
    c = await card();
    expect(c.querySelector('.card-head [data-verdict]')).toHaveAttribute('data-verdict', 'no detectable gain');
    expect(within(c).getAllByText(/^Across 2021–2025 \(pooled\), adding the wOBA forecast.*The interval includes zero: no detectable gain\.$/)).toHaveLength(1);
    expect(within(c).queryByText(/adds information about/)).toBeNull();
  });

  it('the overview matrix lists every result, including harmful ones, and selecting a cell opens it', async () => {
    window.location.hash = '#/fantasy?kind=admitted_vs_history_target_forecast&target=woba&outcome=HR';
    const user = userEvent.setup();
    render(<App />);
    await card();
    const harmful = screen.getByRole('button', { name: /Hitter bWAR → AVG: .*Harmful/ });
    await user.click(harmful);
    const c = await card();
    expect(c.querySelector('.card-head [data-verdict]')).toHaveAttribute('data-verdict', 'harmful');
    expect(within(c).getAllByText(/^Across 2021–2025 \(pooled\).*less accurate \(harmful\)\.$/)).toHaveLength(1);
  });

  it('links to the separate Question 2 analysis', async () => {
    window.location.hash = '#/fantasy?kind=target_forecast_added&target=fip&outcome=ERA';
    render(<App />);
    await card();
    expect(screen.getByText('Why a newer, direct test was needed')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Open Fantasy Results (Question 2)' })).toHaveAttribute('href', '#/fantasy-results');
  });

  it('2026 rows are labelled exploratory and never show a p-value', async () => {
    window.location.hash = '#/fantasy?kind=target_forecast_added&target=fip&outcome=ERA&msample=2026';
    render(<App />);
    const c = await card();
    const callout = within(c).getByText(/2026 \(exploratory\): one season/).closest('.callout') as HTMLElement;
    expect(callout).toHaveTextContent(/no p-values \(raw or\s+adjusted\)/);
    expect(callout.textContent).not.toMatch(/\bp\s*=|adjusted p =/);
    const matrices = screen.getByRole('heading', { name: /Overview: every forecast × category result/ }).closest('section') as HTMLElement;
    expect(within(matrices).getAllByText(/2026, exploratory/).length).toBeGreaterThan(0);
    expect(within(matrices).queryByRole('columnheader', { name: 'Adjusted p' })).toBeNull();
    expect(within(matrices).getAllByText(/Exploratory 2026 values: intervals only, no p-values\./).length).toBeGreaterThan(0);
  });
});
