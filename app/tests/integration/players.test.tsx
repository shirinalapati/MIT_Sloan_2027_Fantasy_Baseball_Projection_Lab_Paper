import { beforeEach, describe, expect, it } from 'vitest';
import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import App from '../../src/App';
import { clearDataCache } from '../../src/data/load';
import type { DirectTargets } from '../../src/data/schemas';
import { installDataFetch, readData } from '../helpers/data';
import { caseArithmetic, categoryText } from '../../src/lib/simple';

const T = { timeout: 15000 };
const dt = readData<DirectTargets>('direct_targets');

beforeEach(() => {
  clearDataCache();
  installDataFetch();
  window.location.hash = '#/';
});

describe('Player Stories (flow H)', () => {
  it('opens with one typical case that improved and one that got worse, with recomputed errors', async () => {
    window.location.hash = '#/players';
    render(<App />);
    const pair = (await screen.findByRole('heading', { level: 2, name: 'Two typical cases, two different outcomes' }, T)).closest('section') as HTMLElement;
    const cards = within(pair).getAllByRole('article');
    expect(cards).toHaveLength(2);
    expect(within(cards[0]).getByText('Forecast improved')).toBeInTheDocument();
    expect(within(cards[1]).getByText('Forecast got worse')).toBeInTheDocument();
    for (const card of cards) {
      const name = within(card).getByRole('heading', { level: 3 }).textContent ?? '';
      const c = dt.cases.find((x) => x.player === name && /median/.test(x.selection))!;
      expect(c).toBeDefined();
      const cat = categoryText(c.target);
      const d = cat.kind === 'count' ? 1 : cat.digits;
      const a = caseArithmetic(c);
      expect(card).toHaveTextContent(`Miss before: ${a.errorBefore.toFixed(d)}`);
      expect(card).toHaveTextContent(`after: ${a.errorAfter.toFixed(d)}`);
      expect(card).toHaveTextContent(`${a.helped ? 'shrank' : 'grew'} by ${Math.abs(a.change).toFixed(d)} ${cat.unit}`);
      expect(card).toHaveTextContent('Typical case');
    }
  });

  it('the other typical cases are listed without repeating the featured pair', async () => {
    window.location.hash = '#/players';
    render(<App />);
    const other = (await screen.findByRole('heading', { level: 2, name: 'The other typical cases' }, T)).closest('section') as HTMLElement;
    const typical = dt.cases.filter((c) => /median/.test(c.selection));
    expect(within(other).getAllByRole('article')).toHaveLength(typical.length - 2);
  });

  it('extreme cases are labelled as not representative', async () => {
    window.location.hash = '#/players';
    const user = userEvent.setup();
    render(<App />);
    await screen.findByRole('heading', { level: 2, name: 'Two typical cases, two different outcomes' }, T);
    await user.click(screen.getByRole('radio', { name: 'Biggest improvement (extreme)' }));
    expect(await screen.findByText('Extreme cases are not typical', {}, T)).toBeInTheDocument();
    expect(window.location.hash).toContain('rule=best');
    for (const card of screen.getAllByRole('article')) expect(card).toHaveTextContent(/Extreme case: biggest improvement/);
  });

  it('a category deep link shows only that category, and links lead to all cases', async () => {
    window.location.hash = '#/players?category=sb';
    render(<App />);
    const browse = (await screen.findByRole('heading', { level: 2, name: 'Browse the declared cases' }, T)).closest('section') as HTMLElement;
    const cards = within(browse).getAllByRole('article');
    expect(cards.length).toBeGreaterThan(0);
    for (const c of cards) expect(c).toHaveTextContent('Stolen bases');
    expect(screen.getByRole('link', { name: /All cases and the original study's casebook/ })).toHaveAttribute('href', '#/research/cases');
    expect(screen.getByText(/not FanGraphs' Stuff\+/)).toBeInTheDocument();
  });
});
