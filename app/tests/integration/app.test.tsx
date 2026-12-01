import { beforeEach, describe, expect, it } from 'vitest';
import { render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import App, { NAV } from '../../src/App';
import { clearDataCache } from '../../src/data/load';
import { installDataFetch } from '../helpers/data';

const T = { timeout: 15000 };

beforeEach(() => {
  clearDataCache();
  installDataFetch();
  window.location.hash = '#/';
});

const H1: Record<string, RegExp> = {
  '/': /Which baseball stats actually help predict next season\?/,
  '/explore': /Does this stat help predict next season\?/,
  '/fantasy-results': /Which stats help forecast fantasy categories\?/,
  '/players': /What adding stats did to real forecasts/,
  '/how-it-works': /How the study works/,
};

describe('app shell: five destinations', () => {
  it('has exactly the five primary links, and each opens its page with aria-current', async () => {
    const user = userEvent.setup();
    render(<App />);
    await screen.findByRole('heading', { level: 1, name: H1['/'] }, T);
    const nav = screen.getByRole('navigation', { name: 'Main' });
    expect(within(nav).getAllByRole('link')).toHaveLength(5);
    expect(Object.keys(H1).sort()).toEqual(NAV.map((n) => n.path).sort());
    for (const item of NAV) {
      await user.click(within(nav).getByRole('link', { name: item.label }));
      expect(await screen.findByRole('heading', { level: 1, name: H1[item.path] }, T)).toBeInTheDocument();
      expect(within(nav).getByRole('link', { name: item.label })).toHaveAttribute('aria-current', 'page');
    }
  });

  it('the theme control sets and clears a manual theme', async () => {
    const user = userEvent.setup();
    render(<App />);
    await screen.findByRole('heading', { level: 1, name: H1['/'] }, T);
    await user.click(screen.getAllByRole('radio', { name: 'Dark' })[0]);
    expect(document.documentElement).toHaveAttribute('data-theme', 'dark');
    await user.click(screen.getAllByRole('radio', { name: 'System' })[0]);
    expect(document.documentElement).not.toHaveAttribute('data-theme');
  });

  it('the footer keeps the data-rights line, links only to public pages, and has no GitHub Issues link', async () => {
    render(<App />);
    await screen.findByRole('heading', { level: 1, name: H1['/'] }, T);
    const footer = document.querySelector('.site-footer') as HTMLElement;
    expect(within(footer).getByText(/© MLB Advanced Media/)).toBeInTheDocument();
    expect(within(footer).getByRole('link', { name: 'How fantasy baseball works' })).toHaveAttribute('href', '#/how-it-works/fantasy-baseball');
    expect(within(footer).queryByRole('link', { name: /Technical documentation|exploratory bridge|Model comparison|player cases/ })).toBeNull();
    expect(within(footer).queryByRole('link', { name: /Issues/ })).toBeNull();
  });
});

describe('old bookmarks redirect without breaking', () => {
  const cases: Array<[string, RegExp, string]> = [
    ['#/explorer?metric=sprint_speed&target=baserunning_rv', H1['/explore'], '#/explore?group=performance&target=baserunning_rv&metric=sprint_speed'],
    ['#/targets?target=sb', H1['/fantasy-results'], '#/fantasy-results?category=sb'],
    ['#/fantasy?kind=target_forecast_added&target=fip&outcome=ERA', H1['/fantasy-results'], '#/fantasy-results'],
    ['#/research/cases', H1['/players'], '#/players'],
    ['#/research/models?target=pitching_fip', H1['/how-it-works'], '#/how-it-works'],
    ['#/how-it-works/technical', H1['/how-it-works'], '#/how-it-works'],
    ['#/value-lab', H1['/how-it-works'], '#/how-it-works?retired=value-lab'],
  ];
  for (const [from, h1, to] of cases) {
    it(`${from} → ${to}`, async () => {
      window.location.hash = from;
      render(<App />);
      expect(await screen.findByRole('heading', { level: 1, name: h1 }, T)).toBeInTheDocument();
      await waitFor(() => expect(window.location.hash).toBe(to));
    });
  }

  it('the retired Value Lab explains why it is gone', async () => {
    window.location.hash = '#/value-lab';
    render(<App />);
    expect(await screen.findByText('The Value Lab calculator has been retired', {}, T)).toBeInTheDocument();
  });

  it('an unknown address shows a page-not-found message', async () => {
    window.location.hash = '#/no-such-page';
    render(<App />);
    expect(await screen.findByRole('heading', { level: 1, name: 'Page not found' }, T)).toBeInTheDocument();
  });
});

