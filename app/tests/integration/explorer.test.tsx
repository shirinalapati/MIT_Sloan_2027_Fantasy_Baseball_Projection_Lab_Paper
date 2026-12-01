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

async function resultCard() {
  const heading = await screen.findByRole('heading', { level: 2, name: /→/ }, T);
  return heading.closest('article') as HTMLElement;
}

describe('Metric → Target Explorer', () => {
  it('sprint speed × baserunning renders Projection and the published numbers', async () => {
    window.location.hash = '#/research/metric?metric=sprint_speed&target=baserunning_rv';
    render(<App />);
    const card = await resultCard();
    expect(within(card).getByRole('heading', { level: 2 })).toHaveTextContent('Statcast sprint speed → Next-season baserunning run-value rate');
    expect(card.querySelector('.card-head [data-verdict]')).toHaveAttribute('data-verdict', 'Projection');
    // one estimand, one interval: the pooled estimate carries its own player-cluster interval;
    // the published seven-fold average is shown separately, with no interval beside it
    expect(within(card).getAllByText('−3.99%').length).toBeGreaterThan(0);
    expect(within(card).getByText('95% player-cluster interval [−5.11, −2.82]')).toBeInTheDocument();
    expect(within(card).getAllByText('−4.28%').length).toBeGreaterThan(0);
    expect(within(card).queryByText('95% CI [−5.15, −3.02]')).toBeNull();
    expect(within(card).getByText('mean of fold changes; no interval of its own')).toBeInTheDocument();
    expect(within(card).getByText('7 of 7')).toBeInTheDocument();
    expect(within(card).getByText('Statistical finding.')).toBeInTheDocument();
    expect(within(card).getByText('0.92')).toBeInTheDocument(); // reliability r
    // metadata block
    expect(within(card).getByText('sloan2027/tables/table7_reason_codes_208.csv')).toBeInTheDocument();
    expect(within(card).getByText(/Evidence tier: Historical research evidence/)).toBeInTheDocument();
  });

  it('switching the target shows the same metric failing for wOBA, and "Not evaluated" for FIP', async () => {
    window.location.hash = '#/research/metric?metric=sprint_speed&target=baserunning_rv';
    const user = userEvent.setup();
    render(<App />);
    await resultCard();
    await user.click(screen.getByRole('radio', { name: 'wOBA' }));
    let card = await resultCard();
    expect(card.querySelector('.card-head [data-verdict]')).toHaveAttribute('data-verdict', 'Diagnostic');
    expect(within(card).getAllByText('+0.08%').length).toBeGreaterThan(0);
    expect(within(card).getByText(/label is human-specified/)).toBeInTheDocument();

    await user.click(screen.getByRole('radio', { name: 'FIP' }));
    card = await resultCard();
    expect(card.querySelector('.card-head [data-verdict]')).toHaveAttribute('data-verdict', 'Not evaluated');
    expect(within(card).getByText(/No verdict exists for this pair/)).toBeInTheDocument();
    expect(within(card).queryByText('Projection')).toBeNull();
  });

  it('the metric search filters the catalog and selects a metric', async () => {
    window.location.hash = '#/research/metric?metric=sprint_speed&target=pitching_fip';
    const user = userEvent.setup();
    render(<App />);
    await resultCard();
    const box = screen.getByRole('combobox', { name: /Metric/ });
    await user.click(box);
    await user.type(box, 'pitch-quality');
    const option = await screen.findByRole('option', { name: /Pitch-quality score/ });
    await user.click(option);
    const card = await resultCard();
    expect(within(card).getByRole('heading', { level: 2 })).toHaveTextContent(/Pitch-quality score.*→ Next-season FIP/);
    expect(card.querySelector('.card-head [data-verdict]')).toHaveAttribute('data-verdict', 'Projection');
    expect(window.location.hash).toContain('metric=stuff_plus');
  });

  it('lists the metric across all six targets, with "Not evaluated" rows', async () => {
    window.location.hash = '#/research/metric?metric=sprint_speed&target=baserunning_rv';
    render(<App />);
    await resultCard();
    const across = screen.getByRole('heading', { name: 'Same metric, different targets' }).closest('section') as HTMLElement;
    expect(within(across).getAllByText('Not evaluated').length).toBeGreaterThanOrEqual(2);
    expect(within(across).getByRole('img', { name: /Next-season baserunning run-value rate: Projection: −3\.99%/ })).toBeTruthy();
  });

  it('a fantasy category shows that pair\'s own Question 2 evaluation, via the deep link', async () => {
    window.location.hash = '#/research/metric?metric=sprint_speed&target=sb';
    render(<App />);
    const card = await resultCard();
    expect(within(card).getByRole('heading', { level: 2 })).toHaveTextContent('Statcast sprint speed → Stolen bases (SB) (fantasy category, Question 2)');
    expect(card).toHaveAttribute('data-question', '2');
    expect(card.querySelector('.card-head [data-verdict]')).toHaveAttribute('data-verdict', 'Projection');
    expect(within(card).getByText(/No Question 1 verdict is carried over/)).toBeInTheDocument();
    expect(within(card).getByText('7 of 8')).toBeInTheDocument(); // folds improved, full-history window
    expect(within(card).getByText('4 of 6')).toBeInTheDocument(); // windows admitted
    expect(within(card).getByRole('listitem', { name: '2021: Diagnostic, not admitted' })).toBeInTheDocument();
    expect(within(card).getByRole('listitem', { name: '2026 (full history): Projection, admitted' })).toBeInTheDocument();
    expect(within(card).getByText(/Adds repeatable out-of-time information/)).toBeInTheDocument(); // window-2026 rationale
    expect(within(card).getByText('Human-assigned: process flag')).toBeInTheDocument();
    // never the Question 1 numbers for baserunning
    expect(within(card).queryByText('−4.28%')).toBeNull();
    expect(screen.getByRole('radio', { name: 'SB' })).toBeChecked();
    expect(screen.getByRole('radio', { name: 'Baserunning' })).not.toBeChecked();
  });

  it('a catalog metric not evaluated for a fantasy category shows "Not evaluated" with the eligibility reason', async () => {
    window.location.hash = '#/research/metric?metric=sprint_speed&target=hr';
    render(<App />);
    const card = await resultCard();
    expect(card.querySelector('.card-head [data-verdict]')).toHaveAttribute('data-verdict', 'Not evaluated');
    expect(within(card).getByText(/family 'speed' is outside the a priori relevance screen for HR/)).toBeInTheDocument();
    expect(within(card).queryByText('Projection')).toBeNull();
    expect(within(card).getByRole('button', { name: /SB: Projection/ })).toBeInTheDocument();
  });

  it('switches between the two target groups and lists the metric in every fantasy category', async () => {
    window.location.hash = '#/research/metric?metric=sprint_speed&target=baserunning_rv';
    const user = userEvent.setup();
    render(<App />);
    await resultCard();
    const q2 = screen.getByRole('heading', { name: 'Same metric, fantasy categories (Question 2)' }).closest('section') as HTMLElement;
    expect(within(q2).getAllByText('Not evaluated').length).toBe(3);
    expect(within(q2).getByText(/outside the a priori relevance screen for HR/)).toBeInTheDocument();
    await user.click(screen.getByRole('radio', { name: 'SB' }));
    const card = await resultCard();
    expect(card).toHaveAttribute('data-question', '2');
    expect(window.location.hash).toContain('target=sb');
    await user.click(screen.getByRole('radio', { name: 'Baserunning' }));
    const back = await resultCard();
    expect(back).not.toHaveAttribute('data-question');
    expect(within(back).getAllByText('−4.28%').length).toBeGreaterThan(0);
  });
});
