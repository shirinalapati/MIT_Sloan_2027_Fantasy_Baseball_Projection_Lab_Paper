import { beforeEach, describe, expect, it } from 'vitest';
import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import App from '../../src/App';
import { clearDataCache } from '../../src/data/load';
import type { DirectTargets } from '../../src/data/schemas';
import { installDataFetch, readData } from '../helpers/data';
import { findDirectComparison, primaryComparison, retro2026 } from '../../src/lib/direct';
import { buildGuide, EVIDENCE_TEXT } from '../../src/lib/guide';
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
  it('opens with the category guide and picker, says what was not tested, and promises no 2027 projections', async () => {
    window.location.hash = '#/fantasy-results';
    render(<App />);
    const group = await screen.findByRole('group', { name: 'Fantasy category' }, T);
    expect(within(group).getAllByRole('button')).toHaveLength(4);
    expect(within(group).getByRole('button', { name: /Home runs/ })).toHaveAttribute('aria-pressed', 'true');
    expect(screen.getByRole('heading', { level: 2, name: 'What to look at for each category' })).toBeInTheDocument();
    expect(screen.getByText(/I tested four of the ten standard 5×5 fantasy categories/)).toBeInTheDocument();
    expect(screen.getByText(/Runs, RBI, batting average, wins, saves and strikeouts were not tested directly/)).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'How fantasy baseball works' })).toHaveAttribute('href', '#/how-it-works/fantasy-baseball');
    expect(screen.getByText(/There are no 2027 projections or player rankings here/)).toBeInTheDocument();
  });

  it('the guide card for each category is built from the data: kept stats, popular misses, native-unit gain and evidence words', async () => {
    window.location.hash = '#/fantasy-results';
    render(<App />);
    await screen.findByRole('heading', { level: 2, name: 'What to look at for each category' }, T);
    for (const t of dt.targets) {
      const g = buildGuide(dt, t.id);
      const c = categoryText(t.id);
      const card = screen.getByRole('heading', { level: 3, name: c.title }).closest('article') as HTMLElement;
      for (const s of g.consistent.slice(0, 5)) expect(card).toHaveTextContent(`${s.name} kept in ${s.kept} of ${s.windows} years`);
      for (const m of g.misses) expect(card).toHaveTextContent(m.reason);
      const r = primaryComparison(dt, t.id, 'C vs A')!;
      expect(card).toHaveTextContent(`${r.rmse_b.toFixed(c.digits)} → ${r.rmse_a.toFixed(c.digits)} ${c.unit}`);
      expect(card).toHaveTextContent(EVIDENCE_TEXT[g.evidence]);
      expect(card).not.toHaveTextContent(/draft pick|win your league|sleeper|buy low/i);
    }
    const hr = screen.getByRole('heading', { level: 3, name: 'Home runs' }).closest('article') as HTMLElement;
    expect(hr).toHaveTextContent('Exit velocity kept in 6 of 6 years');
    expect(hr).toHaveTextContent(/repeat the player's own home-run record, so they are not new information: isolated power \(ISO\)/);
    expect(hr).toHaveTextContent(/Playing time drives much of the difference/);
    const g = buildGuide(dt, 'hr');
    expect(hr).toHaveTextContent(`changed only about ${g.sharedPicks!.topN - g.sharedPicks!.shared} of the ${g.sharedPicks!.topN} names`);
    const era = screen.getByRole('heading', { level: 3, name: categoryText('era').title }).closest('article') as HTMLElement;
    expect(era).toHaveTextContent(/A model given every available statistic was more accurate still/);
    expect(era).toHaveTextContent(/at least 20 innings the next season/);
  });

  it('a guide card button opens that category in full and keeps it in the URL', async () => {
    const user = userEvent.setup();
    window.location.hash = '#/fantasy-results';
    render(<App />);
    await user.click(await screen.findByRole('button', { name: 'See the full ERA result' }, T));
    expect(await screen.findByRole('heading', { level: 2, name: categoryText('era').title }, T)).toBeInTheDocument();
    expect(window.location.hash).toContain('category=era');
    expect(screen.getByRole('button', { name: 'Full ERA result shown below' })).toHaveAttribute('aria-pressed', 'true');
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
    expect(box).toHaveTextContent(/One season cannot confirm or overturn the 2021–2025 result\./);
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
    const fig = within(s).getAllByText(/Typical prediction error for stolen bases/)[0].closest('figure') as HTMLElement;
    expect(fig).toHaveTextContent(/statisticians call this RMSE/);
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

  it('codes, file paths and checksums stay out of the page; one "For researchers" link opens the complete research view', async () => {
    const s = await story('hr');
    expect(within(s).getByRole('link', { name: /full research view for HR/ })).toHaveAttribute('href', '#/research/fantasy?target=hr');
    expect(within(s).getByRole('link', { name: /earlier exploratory bridge/ })).toHaveAttribute('href', '#/research/bridge');
    const page = document.body.textContent ?? '';
    for (const leak of ['C vs A', 'KS_enet', '.csv', 'sha256', 'xwoba_w2', 'ΔRMSE', 'hr_rate_m3', 'Adjusted p', 'Study label']) {
      expect(page, leak).not.toContain(leak);
    }
  });
});
