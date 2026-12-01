import { beforeEach, describe, expect, it } from 'vitest';
import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import App from '../../src/App';
import { clearDataCache } from '../../src/data/load';
import type { DirectTargets } from '../../src/data/schemas';
import { installDataFetch, readData } from '../helpers/data';
import { findDirectComparison, primaryComparison, retro2026 } from '../../src/lib/direct';
import { categoryText, fmtSig } from '../../src/lib/simple';
import { fmtPct } from '../../src/lib/format';

const T = { timeout: 15000 };
const dt = readData<DirectTargets>('direct_targets');

beforeEach(() => {
  clearDataCache();
  installDataFetch();
  window.location.hash = '#/';
});

async function story(id: string): Promise<HTMLElement> {
  window.location.hash = `#/fantasy-results?category=${id}`;
  render(<App />);
  const h = await screen.findByRole('heading', { level: 2, name: categoryText(id).title }, T);
  return h.closest('section') as HTMLElement;
}

describe('Fantasy Results (flows B–E)', () => {
  it('opens with the four category cards and says what was not tested', async () => {
    window.location.hash = '#/fantasy-results';
    render(<App />);
    const group = await screen.findByRole('group', { name: 'Fantasy category' }, T);
    expect(within(group).getAllByRole('button')).toHaveLength(4);
    expect(within(group).getByRole('button', { name: /Home runs/ })).toHaveAttribute('aria-pressed', 'true');
    expect(screen.getByText(/four of the ten standard 5×5 rotisserie categories/)).toBeInTheDocument();
    expect(screen.getByText(/Wins, runs, RBI, strikeouts, saves and batting average were not tested directly/)).toBeInTheDocument();
  });

  it('HR: the gain is a smaller typical miss in home runs, not extra home runs; one real case; an honest 2026 note (flow B)', async () => {
    const s = await story('hr');
    const r = primaryComparison(dt, 'hr', 'C vs A')!;
    expect(s).toHaveTextContent(`the typical miss shrank from ${r.rmse_b.toFixed(2)} to ${r.rmse_a.toFixed(2)} HR, about ${fmtSig(r.rmse_b - r.rmse_a)} HR smaller`);
    expect(s).toHaveTextContent('not extra home runs for any player');
    const y = retro2026(dt, 'hr', 'C vs A')!;
    const box = within(s).getByRole('heading', { name: '2026 check (exploratory)' }).closest('div') as HTMLElement;
    expect(box).toHaveTextContent(fmtPct(y.delta_pct));
    expect(box).toHaveTextContent(/Inconclusive: the uncertainty range includes no change/);
    expect(box).toHaveTextContent(/no p-value is reported/);
    expect(box).not.toHaveTextContent(/p =|adjusted p/i);
    expect(within(s).getByRole('heading', { name: /A real example: Jonah Heim/ })).toBeInTheDocument();
  });

  it('SB: the tiny native-unit gain is stated plainly, with no draft or points claims (flow C)', async () => {
    const s = await story('sb');
    const r = primaryComparison(dt, 'sb', 'C vs A')!;
    expect(s).toHaveTextContent(`about ${fmtSig(r.rmse_b - r.rmse_a)} SB smaller`);
    expect(s).toHaveTextContent('In practical terms the gain is tiny');
    expect(s).not.toHaveTextContent(/draft pick|win your league|extra steals/i);
  });

  it('ERA: the next-season workload condition and the direct-vs-bridge tie are visible; the tuned elastic net beat the selected statistics (flow D)', async () => {
    const s = await story('era');
    expect(s).toHaveTextContent(/statistically tied/);
    expect(s).toHaveTextContent(/a well-tuned model using every available statistic was more accurate than the selected statistics/);
    const en = findDirectComparison(dt, 'era', 'KS_enet vs C')!;
    expect(en.ci_high_pct).toBeLessThan(0);
    expect(s).toHaveTextContent(/at least 20 innings the next season/);
    expect(s).toHaveTextContent(/describe pitchers who kept pitching/);
  });

  it('WHIP: the clearest direct-over-bridge gain, plus the elastic-net reality check (flow E)', async () => {
    const s = await story('whip');
    const cb = primaryComparison(dt, 'whip', 'C vs B')!;
    expect(cb.verdict).toBe('adds information (player level)');
    expect(s).toHaveTextContent(/This is the clearest case where the direct route won/);
    expect(s).toHaveTextContent(/more accurate than the selected statistics/);
  });

  it('the error chart starts at zero and lists every model with its RMSE', async () => {
    const s = await story('sb');
    const fig = within(s).getAllByText(/Typical forecast miss for stolen bases/)[0].closest('figure') as HTMLElement;
    expect(fig).toHaveTextContent('Bars start at zero');
    const r = primaryComparison(dt, 'sb', 'C vs A')!;
    expect(fig).toHaveTextContent(`${r.rmse_b.toFixed(2)} SB`);
    expect(fig).toHaveTextContent(`${r.rmse_a.toFixed(2)} SB`);
  });

  it('picking another category updates the URL and the story', async () => {
    const user = userEvent.setup();
    await story('hr');
    await user.click(screen.getByRole('button', { name: /^WHIP/ }));
    expect(await screen.findByRole('heading', { level: 2, name: categoryText('whip').title }, T)).toBeInTheDocument();
    expect(window.location.hash).toContain('category=whip');
  });

  it('full research details give the exact registered numbers and link to the complete research view', async () => {
    const s = await story('hr');
    const r = primaryComparison(dt, 'hr', 'C vs A')!;
    const details = within(s).getByText('Full research details').closest('details') as HTMLElement;
    expect(details).not.toHaveAttribute('open');
    expect(details).toHaveTextContent(fmtPct(r.delta_pct));
    expect(within(details).getByRole('link', { name: /Open the complete research view for HR/ })).toHaveAttribute('href', '#/research/fantasy?target=hr');
  });
});
