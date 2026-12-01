import { beforeEach, describe, expect, it } from 'vitest';
import { render, screen, within } from '@testing-library/react';
import App from '../../src/App';
import { clearDataCache } from '../../src/data/load';
import type { DirectTargets, Metric, Target } from '../../src/data/schemas';
import { installDataFetch, readData } from '../helpers/data';
import { primaryComparison } from '../../src/lib/direct';
import { caseArithmetic, categoryText, fmtSig } from '../../src/lib/simple';

const T = { timeout: 15000 };
const dt = readData<DirectTargets>('direct_targets');

beforeEach(() => {
  clearDataCache();
  installDataFetch();
  window.location.hash = '#/';
});

describe('Home: understandable in under a minute (flow A)', () => {
  it('leads with one promise, two actions and an honest note', async () => {
    render(<App />);
    expect(await screen.findByRole('heading', { level: 1, name: 'Which baseball stats actually help predict next season?' }, T)).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Explore a stat' })).toHaveAttribute('href', '#/explore');
    expect(screen.getByRole('link', { name: 'See fantasy findings' })).toHaveAttribute('href', '#/fantasy-results');
    expect(screen.getByText('Research on previous MLB seasons · Not live projections or 2027 player picks')).toBeInTheDocument();
  });

  it('states the two questions with counts from the data', async () => {
    render(<App />);
    const q = (await screen.findByRole('heading', { level: 2, name: 'Two questions' }, T)).closest('section') as HTMLElement;
    const metrics = readData<Metric[]>('metrics');
    const targets = readData<Target[]>('targets');
    const nEval = targets.reduce((s, t) => s + t.n_candidates, 0);
    expect(q).toHaveTextContent(`${metrics.length} public metrics`);
    expect(q).toHaveTextContent(`(${nEval} tests)`);
    expect(q).toHaveTextContent(`${dt.meta.n_new_evaluations} separate tests`);
    expect(q).toHaveTextContent(/home runs, stolen bases, ERA and WHIP/);
  });

  it('shows three findings; the fantasy tiles give each gain in native units, computed from the data', async () => {
    render(<App />);
    const found = (await screen.findByRole('heading', { level: 2, name: 'What I found' }, T)).closest('section') as HTMLElement;
    expect(within(found).getByRole('heading', { name: 'The same stat can have different jobs' })).toBeInTheDocument();
    expect(within(found).getByRole('heading', { name: /Better predictions aren't automatically big fantasy gains/ })).toBeInTheDocument();
    expect(within(found).getByRole('heading', { name: /More stats isn't always better, and neither is fewer/ })).toBeInTheDocument();
    const tiles = within(found).getAllByRole('link').filter((a) => a.getAttribute('href')?.startsWith('#/fantasy-results?category='));
    expect(tiles).toHaveLength(dt.targets.length);
    for (const t of dt.targets) {
      const r = primaryComparison(dt, t.id, 'C vs A')!;
      const c = categoryText(t.id);
      const tile = tiles.find((a) => a.getAttribute('href') === `#/fantasy-results?category=${t.id}`) as HTMLElement;
      expect(tile).toHaveTextContent(c.title);
      expect(tile).toHaveTextContent(`${fmtSig(r.rmse_b - r.rmse_a)} ${c.unit}`);
    }
    expect(found).toHaveTextContent('not extra home runs or steals for anyone');
    expect(found).toHaveTextContent(/none of the four gains could be confirmed/);
  });

  it('finding 3 names the targets where the tuned every-candidate model beat the qualifying stats (no "selection always wins")', async () => {
    render(<App />);
    const story = (await screen.findByRole('heading', { name: /More stats isn't always better/ }, T)).closest('article') as HTMLElement;
    expect(story).toHaveTextContent(/did better than the qualifying stats for Hitter WAR, Pitcher WAR, ERA and WHIP/);
    expect(story).not.toHaveTextContent(/always beats/i);
  });

  it('the real example is a declared typical case whose arithmetic matches the data', async () => {
    render(<App />);
    const ex = (await screen.findByRole('heading', { level: 2, name: 'One real example' }, T)).closest('section') as HTMLElement;
    const c = dt.cases.find((x) => x.target === 'hr' && /median/.test(x.selection))!;
    const a = caseArithmetic(c);
    expect(ex).toHaveTextContent(c.player);
    expect(ex).toHaveTextContent(`Forecast from past performance alone: ${c.baseline_forecast.toFixed(1)}`);
    expect(ex).toHaveTextContent(`After adding the qualifying stats: ${c.direct_forecast.toFixed(1)}`);
    expect(ex).toHaveTextContent(`${a.helped ? 'shrank' : 'grew'} by ${Math.abs(a.change).toFixed(1)} HR`);
    expect(within(ex).getByRole('link', { name: 'More player stories' })).toHaveAttribute('href', '#/players');
  });

  it('carries no forest plot, abstract or tool grid', async () => {
    render(<App />);
    await screen.findByRole('heading', { level: 2, name: 'What I found' }, T);
    expect(document.querySelector('.forest')).toBeNull();
    expect(document.querySelector('.tool-grid')).toBeNull();
    expect(screen.queryByText(/Headline contrasts across three evaluation designs/)).toBeNull();
    expect(screen.queryByText(/Original accepted abstract/)).toBeNull();
  });
});
