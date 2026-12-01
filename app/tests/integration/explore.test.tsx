import { beforeEach, describe, expect, it } from 'vitest';
import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import App from '../../src/App';
import { clearDataCache } from '../../src/data/load';
import type { DirectTargets, Evaluation, Q1Pooled } from '../../src/data/schemas';
import { installDataFetch, readData } from '../helpers/data';
import { digitsFor, fmtPct, fmtUnits } from '../../src/lib/format';
import { fmtRange } from '../../src/lib/simple';

const T = { timeout: 15000 };

beforeEach(() => {
  clearDataCache();
  installDataFetch();
  window.location.hash = '#/';
});

async function card(): Promise<HTMLElement> {
  const h = await screen.findByRole('heading', { level: 2, name: /→/ }, T);
  return h.closest('article') as HTMLElement;
}

describe('Explore Metrics (flows F and G)', () => {
  it('defaults to fantasy categories and asks the two questions in order', async () => {
    window.location.hash = '#/explore';
    render(<App />);
    expect(await screen.findByRole('heading', { level: 2, name: /What are you trying to predict\?/ }, T)).toBeInTheDocument();
    expect(screen.getByRole('heading', { level: 2, name: /Which statistic should I test\?/ })).toBeInTheDocument();
    expect(screen.getByRole('radio', { name: 'Fantasy categories' })).toBeChecked();
    expect(screen.getByRole('button', { name: 'Home runs' })).toHaveAttribute('aria-pressed', 'true');
  });

  it('sprint speed → baserunning gives a plain yes with the effect in target units; → wOBA is inconclusive; → SB shows only its own Q2 test', async () => {
    window.location.hash = '#/explore?group=performance&target=baserunning_rv&metric=sprint_speed';
    const user = userEvent.setup();
    render(<App />);
    let c = await card();
    const pooled = readData<Q1Pooled>('q1_pooled');
    const br = pooled.rows.find((e) => e.metric === 'sprint_speed' && e.target === 'baserunning_rv')!;
    expect(c).toHaveAttribute('data-status', 'evaluated');
    expect(within(c).getByText(/^Yes: adding Statcast sprint speed made baserunning forecasts more accurate/)).toBeInTheDocument();
    // the plain layer shows the pooled estimate with its own interval (one estimand, one interval)
    const base = br.pooled_base_rmse!;
    const dg = digitsFor([base, base + br.pooled_delta_rmse, br.pooled_delta_rmse]);
    expect(c.querySelector('.effect')).toHaveTextContent(`${fmtUnits(base, dg)} → ${fmtUnits(base + br.pooled_delta_rmse, dg)}`);
    expect(c.querySelector('.effect')).toHaveTextContent(fmtPct(br.pooled_pct));
    expect(c.querySelector('.uncertainty')).toHaveTextContent(fmtRange(br.pooled_ci_low_pct!, br.pooled_ci_high_pct!));
    const ev = readData<Evaluation[]>('evaluations');
    const fold = ev.find((e) => e.metric === 'sprint_speed' && e.target === 'baserunning_rv')!;
    expect(c.querySelector('.effect')).not.toHaveTextContent(fmtPct(fold.delta_pct));
    expect(within(c).getByText('Earned a place in the forecast')).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: 'wOBA' }));
    c = await card();
    expect(within(c).getByText(/couldn't establish a reliable improvement from adding Statcast sprint speed to wOBA/)).toBeInTheDocument();
    expect(within(c).getByText('Did not earn a place')).toBeInTheDocument();
    expect(c).toHaveTextContent(/includes no change: inconclusive in this test/);
    expect(window.location.hash).toContain('target=hitting_woba');
    expect(window.location.hash).toContain('metric=sprint_speed');

    await user.click(screen.getByRole('radio', { name: 'Fantasy categories' }));
    await user.click(await screen.findByRole('button', { name: 'Stolen bases' }, T));
    c = await card();
    expect(c).toHaveTextContent(/Fantasy extension/);
    expect(within(c).getByText(/^Yes, in the latest window: Statcast sprint speed passed the qualifying test for stolen bases/)).toBeInTheDocument();
    // a screening result inside the admitted set is never credited with the whole model's gain
    expect(within(c).getByText(/cannot be credited to Statcast sprint speed/)).toBeInTheDocument();
    // no Question 1 wording or numbers leak into a Question 2 card
    expect(within(c).queryByText('Earned a place in the forecast')).toBeNull();
    expect(within(c).queryByText(/Typical forecast miss/)).toBeNull();
    const dt = readData<DirectTargets>('direct_targets');
    const windows = dt.evaluations.filter((e) => e.target === 'sb' && e.feature === 'sprint_speed');
    expect(within(c).getAllByRole('listitem').filter((li) => li.classList.contains('ws-cell'))).toHaveLength(windows.length);
  });

  it('a fantasy pair that was never tested says "Not evaluated" with the registered reason, and no numbers', async () => {
    window.location.hash = '#/explore?group=fantasy&target=hr&metric=sprint_speed';
    render(<App />);
    const c = await card();
    expect(c).toHaveAttribute('data-status', 'not-evaluated');
    expect(within(c).getByText('Not evaluated')).toBeInTheDocument();
    expect(c).toHaveTextContent(/family 'speed' is outside the a priori relevance screen for HR/);
    expect(c).not.toHaveTextContent(/Uncertainty range|Admitted in|Qualifying test/);
    expect(c.querySelector('.effect')).toBeNull();
    expect(c.querySelector('.ws-cells')).toBeNull();
  });

  it('a performance pair that was never tested explains why, without inventing a verdict or interval (flow G)', async () => {
    window.location.hash = '#/explore?group=performance&target=pitching_fip&metric=sprint_speed';
    render(<App />);
    const c = await card();
    expect(c).toHaveAttribute('data-status', 'not-evaluated');
    expect(c).toHaveTextContent(/is a hitter stat, and FIP is a pitcher target/);
    expect(within(c).queryByText(/Diagnostic|Earned a place|Did not earn a place/)).toBeNull();
    expect(c).not.toHaveTextContent(/Uncertainty range/);
  });

  it('the metric search finds a stat and keeps the choice in the URL', async () => {
    window.location.hash = '#/explore?group=performance&target=pitching_fip&metric=k_pct';
    const user = userEvent.setup();
    render(<App />);
    await card();
    const box = screen.getByRole('combobox', { name: /Statistic/ });
    await user.clear(box);
    await user.type(box, 'pitch-quality');
    await user.click(await screen.findByRole('option', { name: /Pitch-quality score/ }, T));
    expect(window.location.hash).toContain('metric=stuff_plus');
    expect(await card()).toHaveTextContent(/FIP/);
  });
});
