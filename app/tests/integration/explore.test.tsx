import { beforeEach, describe, expect, it } from 'vitest';
import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import App from '../../src/App';
import { clearDataCache } from '../../src/data/load';
import type { DirectTargets, Evaluation, Q1Pooled } from '../../src/data/schemas';
import { installDataFetch, readData } from '../helpers/data';
import { fmtPct } from '../../src/lib/format';
import { fmtRange } from '../../src/lib/simple';
import { errorChange, errorSentence, fmtDiff, fmtNum } from '../../src/lib/errorUnits';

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
    // the effect is shown in baseball units from the matched pooled pair, with the percentage underneath
    const ch = errorChange('baserunning_rv', br.pooled_base_rmse, br.pooled_delta_rmse)!;
    expect(c.querySelector('.result-question')).toHaveTextContent(/^Did this statistic help predict /);
    expect(c.querySelector('.effect')).toHaveTextContent(`${fmtNum(ch.before, ch.digits)} → ${fmtNum(ch.after, ch.digits)}`);
    expect(c.querySelector('.effect')).toHaveTextContent(`Difference: ${fmtDiff(ch)} ${ch.unit}`);
    expect(c.querySelector('.effect')).toHaveTextContent(fmtPct(br.pooled_pct));
    expect(c.querySelector('.answer-units')?.textContent).toMatch(/^Adding it reduced the typical .* prediction error from /);
    expect(c).toHaveTextContent(/does not mean any player gained or lost/);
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
    expect(within(c).getByText(/^Yes: in the latest yearly test, Statcast sprint speed passed my prediction tests for stolen bases/)).toBeInTheDocument();
    expect(within(c).getByText('I tested this statistic for this prediction.')).toBeInTheDocument();
    // a screening result inside the admitted set is never credited with the whole model's gain
    expect(within(c).getByText(/cannot be credited to Statcast sprint speed/)).toBeInTheDocument();
    // no Question 1 wording or numbers leak into a Question 2 card
    expect(within(c).queryByText('Earned a place in the forecast')).toBeNull();
    expect(within(c).queryByText(/Typical prediction error/)).toBeNull();
    const dt = readData<DirectTargets>('direct_targets');
    const windows = dt.evaluations.filter((e) => e.target === 'sb' && e.feature === 'sprint_speed');
    expect(within(c).getAllByRole('listitem').filter((li) => li.classList.contains('ws-cell'))).toHaveLength(windows.length);
  });

  it('a fantasy pair that was never tested says "Not tested" with a plain reason, no codes and no numbers', async () => {
    window.location.hash = '#/explore?group=fantasy&target=hr&metric=sprint_speed';
    render(<App />);
    const c = await card();
    expect(c).toHaveAttribute('data-status', 'not-evaluated');
    expect(within(c).getByText('Not applicable')).toBeInTheDocument();
    expect(c).toHaveTextContent(
      'I did not test this statistic as an addition for this prediction because its family of stats was ruled out before testing as not plausibly related to this category.',
    );
    expect(c).not.toHaveTextContent(/a priori relevance screen|excluded_|Registered reason/);
    expect(within(c).getByRole('link', { name: 'full research view for this pair' })).toHaveAttribute('href', '#/research/metric?metric=sprint_speed&target=hr');
    expect(c).not.toHaveTextContent(/Uncertainty range|Kept in|Prediction test/);
    expect(c.querySelector('.effect')).toBeNull();
    expect(c.querySelector('.ws-cells')).toBeNull();
  });

  it('a performance pair that was never tested explains why, without inventing a verdict or interval (flow G)', async () => {
    window.location.hash = '#/explore?group=performance&target=pitching_fip&metric=sprint_speed';
    render(<App />);
    const c = await card();
    expect(c).toHaveAttribute('data-status', 'not-evaluated');
    expect(c).toHaveTextContent(/I did not test this statistic as an addition for this prediction because Statcast sprint speed is a hitter stat, and FIP is a pitcher target/);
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

describe('Explore Metrics: plain words on the public card, provenance only in the research view', () => {
  it('an evaluated performance card says it was tested, names the overlap in words and shows no codes, paths or checksums', async () => {
    window.location.hash = '#/explore?group=performance&target=hitting_woba&metric=xwoba_w2';
    render(<App />);
    const c = await card();
    expect(within(c).getByText('I tested this statistic for this prediction.')).toBeInTheDocument();
    const ev = readData<Evaluation[]>('evaluations').find((e) => e.metric === 'xwoba_w2' && e.target === 'hitting_woba')!;
    if (ev.max_corr_partner) expect(c).not.toHaveTextContent(new RegExp(`\\b${ev.max_corr_partner}\\b`));
    expect(c).not.toHaveTextContent(/sha256|\.csv|Study label|Reason code|Full research details/);
    expect(within(c).getByRole('link', { name: 'full research view for this pair' })).toBeInTheDocument();
  });

  it('defines the chosen target in plain words, and the search list shows no feature codes', async () => {
    window.location.hash = '#/explore?group=fantasy&target=whip';
    render(<App />);
    await card();
    expect(screen.getByText(/walks plus hits a pitcher allows per inning \(lower is better\)\./)).toBeInTheDocument();
    const user = userEvent.setup();
    const box = screen.getByRole('combobox', { name: /Statistic/ });
    await user.clear(box);
    await user.type(box, 'rate');
    const opts = await screen.findAllByRole('option', {}, T);
    expect(opts.length).toBeGreaterThan(3);
    for (const o of opts) expect(o.textContent ?? '').not.toMatch(/\b[a-z]+_[a-z0-9_]+\b/);
  });

  it("Stuff+ is labelled as the in-house score, not FanGraphs'", async () => {
    window.location.hash = '#/explore?group=performance&target=pitching_fip&metric=stuff_plus';
    render(<App />);
    const c = await card();
    expect(c).toHaveTextContent("not FanGraphs' Stuff+");
  });
});

describe('fantasy results in baseball units', () => {
  it('PA-weighted 3-year wOBA → home runs: error before, after and the difference, from the same window', async () => {
    window.location.hash = '#/explore?group=fantasy&target=hr&metric=woba_w3';
    render(<App />);
    const c = await card();
    const dt = readData<DirectTargets>('direct_targets');
    const final = dt.evaluations.filter((e) => e.target === 'hr' && e.feature === 'woba_w3').sort((a, b) => b.window_T - a.window_T)[0];
    const ch = errorChange('hr', final.baseline_rmse, final.oos_rmse_delta)!;
    expect(within(c).getByText('Did this statistic help predict home runs?')).toBeInTheDocument();
    expect(c.querySelector('.answer-units')).toHaveTextContent(errorSentence(ch, 'home-run'));
    expect(c.querySelector('.effect')).toHaveTextContent(`${fmtNum(ch.before, ch.digits)} → ${fmtNum(ch.after, ch.digits)}`);
    expect(c.querySelector('.effect')).toHaveTextContent(`Difference: ${fmtDiff(ch)} home runs`);
    expect(c.querySelector('.effect')).toHaveTextContent(fmtPct(final.delta_pct_of_baseline));
    if (final.window_T === 2026) expect(c.querySelector('.effect')).toHaveTextContent('2026 is exploratory');
    // the single statistic is never credited with the whole selected set's gain
    expect(within(c).getByText(/cannot be credited to/)).toBeInTheDocument();
    expect(c).toHaveTextContent(/does not mean any player gained or lost home runs/);
  });
});

describe('what the starting model already knows', () => {
  it('shows a target-specific explanation that changes with the target', async () => {
    window.location.hash = '#/explore?group=fantasy&target=hr&metric=ev';
    const user = userEvent.setup();
    render(<App />);
    await card();
    expect(screen.getByText('How I predict home runs')).toBeInTheDocument();
    expect(document.querySelector('.how-predict-text')).toHaveTextContent(/projected number of plate appearances built only from those past seasons/);
    expect(document.querySelector('.how-predict-text')).toHaveTextContent(/never sees next season's playing time/);
    await user.click(screen.getByRole('button', { name: 'Stolen bases' }));
    expect(await screen.findByText('How I predict stolen bases', {}, T)).toBeInTheDocument();
    expect(document.querySelector('.how-predict-text')).not.toHaveTextContent(/home park/);
    await user.click(screen.getByRole('radio', { name: 'Baseball performance' }));
    expect(await screen.findByText(/^How I predict /, {}, T)).toBeInTheDocument();
  });

  it('plate appearances for home runs is "Already used in the starting model", not "Not tested"', async () => {
    window.location.hash = '#/explore?group=fantasy&target=hr&metric=pa';
    render(<App />);
    const c = await card();
    expect(c).toHaveAttribute('data-pair-status', 'baseline');
    expect(within(c).getByText('Already used in the starting model')).toBeInTheDocument();
    expect(c).toHaveTextContent(/already one of the inputs the starting model uses/);
    expect(c).not.toHaveTextContent(/not a positive one and not a negative one/);
  });

  it('innings for ERA is already used; park factor for stolen bases (not in that baseline) stays "Not evaluated"', async () => {
    window.location.hash = '#/explore?group=fantasy&target=era&metric=ip';
    const { unmount } = render(<App />);
    expect(await card()).toHaveAttribute('data-pair-status', 'baseline');
    unmount();
    clearDataCache();
    installDataFetch();
    window.location.hash = '#/explore?group=fantasy&target=sb&metric=park_factor';
    render(<App />);
    const c = await card();
    expect(c).toHaveAttribute('data-pair-status', 'not-evaluated');
    expect(within(c).getByText('Not evaluated')).toBeInTheDocument();
  });
});
