import { beforeEach, describe, expect, it } from 'vitest';
import { render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import App, { NAV } from '../../src/App';
import { clearDataCache } from '../../src/data/load';
import { installDataFetch, readData } from '../helpers/data';
import type { DirectTargets, Meta } from '../../src/data/schemas';

const T = { timeout: 15000 };

beforeEach(() => {
  clearDataCache();
  installDataFetch();
  window.location.hash = '#/';
});

const H1: Record<string, RegExp> = {
  '/': /Which baseball stats actually help predict next season\?/,
  '/explore': /Does this stat help predict next season\?/,
  '/fantasy-results': /Do better stats predict fantasy categories better\?/,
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

  it('a research view highlights its parent destination without claiming to be that page', async () => {
    window.location.hash = '#/research/models?target=pitching_fip';
    render(<App />);
    await screen.findByRole('heading', { level: 1, name: 'Model comparison' }, T);
    const nav = screen.getByRole('navigation', { name: 'Main' });
    expect(within(nav).getByRole('link', { name: 'How It Works' })).toHaveAttribute('aria-current', 'true');
    expect(screen.getByText('Research view', { selector: '.research-banner-tag' })).toBeInTheDocument();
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

  it('the footer keeps the data-rights line and links to the research views, with no GitHub Issues link', async () => {
    render(<App />);
    await screen.findByRole('heading', { level: 1, name: H1['/'] }, T);
    const footer = document.querySelector('.site-footer') as HTMLElement;
    expect(within(footer).getByText(/© MLB Advanced Media/)).toBeInTheDocument();
    expect(within(footer).getByRole('link', { name: 'Technical documentation' })).toHaveAttribute('href', '#/how-it-works/technical');
    expect(within(footer).getByRole('link', { name: 'Earlier exploratory bridge' })).toHaveAttribute('href', '#/research/bridge');
    expect(within(footer).queryByRole('link', { name: /Issues/ })).toBeNull();
  });
});

describe('old bookmarks redirect without breaking', () => {
  const cases: Array<[string, RegExp, string]> = [
    ['#/explorer?metric=sprint_speed&target=baserunning_rv', H1['/explore'], '#/explore?group=performance&target=baserunning_rv&metric=sprint_speed'],
    ['#/targets?target=sb', H1['/fantasy-results'], '#/fantasy-results?category=sb'],
    ['#/fantasy?kind=target_forecast_added&target=fip&outcome=ERA', /Earlier exploratory bridge/, '#/research/bridge?kind=target_forecast_added&target=fip&outcome=ERA'],
    ['#/casebook', /All player cases/, '#/research/cases'],
    ['#/models?target=pitching_fip', /Model comparison/, '#/research/models?target=pitching_fip'],
    ['#/methods', /Technical documentation/, '#/how-it-works/technical'],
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

describe('technical documentation keeps every fact, with checksums collapsed', () => {
  it('keeps the accepted abstract verbatim, the verdict rules and the Q2 protocol', async () => {
    window.location.hash = '#/how-it-works/technical';
    render(<App />);
    expect(
      await screen.findByText(/a metric that explains player performance does not necessarily improve a future projection/, {}, T),
    ).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: 'What changed after stronger validation' })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: /Four different things called/ })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: 'Question 2 protocol, in brief' })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: 'Data-provider permissions (both questions)' })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: /Seven pre-specified headline contrasts/ })).toBeInTheDocument();
  });

  it('every source checksum is present but inside a closed disclosure', async () => {
    window.location.hash = '#/how-it-works/technical';
    render(<App />);
    await screen.findByRole('heading', { name: 'Provenance' }, T);
    const meta = readData<Meta>('meta');
    const dt = readData<DirectTargets>('direct_targets');
    for (const hash of [...Object.values(meta.sources_sha256), ...dt.meta.source_files.map((f) => f.sha256)]) {
      const el = screen.getAllByText(hash)[0];
      const details = el.closest('details');
      expect(details).not.toBeNull();
      expect(details).not.toHaveAttribute('open');
    }
    const history = screen.getByRole('heading', { name: /Question 2: experiment history and source checksums/ }).closest('section') as HTMLElement;
    for (const a of dt.meta.protocol.amendments) expect(within(history).getByText(`Amendment ${a}.`)).toBeInTheDocument();
  });
});
