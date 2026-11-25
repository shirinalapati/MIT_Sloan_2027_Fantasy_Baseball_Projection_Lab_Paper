import { beforeEach, describe, expect, it } from 'vitest';
import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import App from '../../src/App';
import { clearDataCache } from '../../src/data/load';
import { installDataFetch } from '../helpers/data';

beforeEach(() => {
  clearDataCache();
  installDataFetch();
});

describe('Player Casebook', () => {
  it('shows the selection note and filters by selection type and player', async () => {
    window.location.hash = '#/casebook?contrast=pitching_fip:stuff_plus';
    const user = userEvent.setup();
    render(<App />);
    expect(await screen.findByText(/the 20 largest forecast increases, the 20 largest decreases/, {}, { timeout: 15000 })).toBeInTheDocument();
    const status = () => screen.getByText(/Showing/, { selector: 'span' }).closest('p') as HTMLElement;
    expect(status()).toHaveTextContent('Showing 60 of 420 cases');
    await user.click(screen.getByRole('radio', { name: 'Largest forecast decreases' }));
    expect(status()).toHaveTextContent('Showing 20 of 420 cases');
    expect(status()).toHaveTextContent(/\d+ improved/);
    expect(status()).toHaveTextContent(/\d+ worsened/);
    await user.click(screen.getByRole('radio', { name: 'Worsened' }));
    expect(status()).toHaveTextContent(/0 improved/);
    // decile chart for the contrast
    expect(screen.getByRole('img', { name: /Share improved by cohort for Stuff\+ → FIP/ })).toBeInTheDocument();
  });

  it('shows the Question 2 fantasy-category cases first, with readable cards and a filterable table', async () => {
    window.location.hash = '#/casebook';
    const user = userEvent.setup();
    render(<App />);
    const heading = await screen.findByRole('heading', { level: 2, name: 'Fantasy category cases (Question 2)' }, { timeout: 15000 });
    const section = heading.closest('section') as HTMLElement;
    const cards = await within(section).findAllByRole('article', {}, { timeout: 15000 });
    expect(cards.map((c) => c.getAttribute('data-case-target'))).toEqual(['hr', 'sb', 'era', 'whip']);
    expect(within(cards[0]).getByText(/Selection rule:/)).toBeInTheDocument();
    expect(within(section).getByText(/count forecast can fall below zero/)).toBeInTheDocument();
    const status = () => within(section).getByText(/^Listing/).closest('[role="status"]') as HTMLElement;
    expect(status()).toHaveTextContent('Listing 20 of 20 fantasy-category cases');
    await user.selectOptions(within(section).getByLabelText('Category'), 'sb');
    expect(status()).toHaveTextContent('Listing 5 of 20');
    await user.selectOptions(within(section).getByLabelText('Selection rule'), 'random');
    expect(status()).toHaveTextContent('Listing 2 of 20');
    await user.selectOptions(within(section).getByLabelText('Selection rule'), 'all');
    await user.type(within(section).getByLabelText('Player name'), 'winker');
    expect(status()).toHaveTextContent('Listing 1 of 20');
    expect(within(section).getByRole('row', { name: /Jesse Winker/ })).toBeInTheDocument();
    // featured cards switch by declared rule
    await user.click(within(section).getByRole('radio', { name: 'Extreme: largest error reduction' }));
    expect(within(section).getAllByText('Selection rule:')[0].parentElement).toHaveTextContent(/largest error reduction/);
    // the original casebook is still on the page
    expect(await screen.findByText(/the 20 largest forecast increases, the 20 largest decreases/, {}, { timeout: 15000 })).toBeInTheDocument();
  });

  it('opens the Question 2 table filtered from a deep link', async () => {
    window.location.hash = '#/casebook?q2t=hr&q2res=hurt';
    render(<App />);
    const heading = await screen.findByRole('heading', { level: 2, name: 'Fantasy category cases (Question 2)' }, { timeout: 15000 });
    const section = heading.closest('section') as HTMLElement;
    const status = await within(section).findByText(/^Listing/, {}, { timeout: 15000 });
    expect(status.closest('[role="status"]')).toHaveTextContent(/Listing 2 of 20/);
  });
});
