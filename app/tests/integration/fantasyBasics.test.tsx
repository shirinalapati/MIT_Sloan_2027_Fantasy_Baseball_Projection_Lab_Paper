import { beforeEach, describe, expect, it } from 'vitest';
import { fireEvent, render, screen, within } from '@testing-library/react';
import App from '../../src/App';
import { clearDataCache } from '../../src/data/load';
import { installDataFetch } from '../helpers/data';
import { COVERAGE_SENTENCE } from '../../src/components/Coverage';
import { FORMAT_SOURCES } from '../../src/lib/fantasyFormats';

const T = { timeout: 15000 };
const GUIDE = '#/how-it-works/fantasy-baseball';

beforeEach(() => {
  clearDataCache();
  installDataFetch();
  window.location.hash = GUIDE;
});

async function openGuide() {
  render(<App />);
  await screen.findByRole('heading', { level: 1, name: 'How fantasy baseball works' }, T);
}

function section(name: string): HTMLElement {
  return screen.getByRole('heading', { level: 2, name }).closest('section') as HTMLElement;
}

describe('How fantasy baseball works', () => {
  it('sits under How It Works without its own navigation item', async () => {
    await openGuide();
    const nav = screen.getByRole('navigation', { name: 'Main' });
    expect(within(nav).getAllByRole('link')).toHaveLength(5);
    expect(within(nav).getByRole('link', { name: 'How It Works' })).toHaveAttribute('aria-current', 'true');
  });

  it('explains the three formats, states the study scope, and makes no popularity ranking', async () => {
    await openGuide();
    const formats = section('Three formats at a glance');
    for (const h of ['Rotisserie (“roto”)', 'Head-to-head categories', 'Head-to-head points'])
      expect(within(formats).getByRole('heading', { level: 3, name: h })).toBeInTheDocument();
    expect(within(formats).getByText(/I don’t rank them|I don't rank them/)).toBeInTheDocument();
    expect(screen.getByText(new RegExp(COVERAGE_SENTENCE.slice(0, 40)))).toBeInTheDocument();
    const fit = section('Where my study fits');
    expect(within(fit).getByText(/not a complete projection or valuation system/)).toBeInTheDocument();
    expect(within(fit).getByText(/I did not test runs, RBI, batting average, wins, saves or strikeouts/)).toBeInTheDocument();
  });

  it('rotisserie example: editing your home runs re-ranks the league', async () => {
    await openGuide();
    const roto = section('Rotisserie: rank in every category');
    expect(within(roto).getByText(/Your team: 11\.5 points, 2nd of 4\./)).toBeInTheDocument();
    fireEvent.change(within(roto).getByLabelText(/^HR \(Home runs\), your team/), { target: { value: '260' } });
    expect(within(roto).getByText(/Your team: 13 points, tied for 1st of 4\./)).toBeInTheDocument();
  });

  it('head-to-head example: the week starts 6–3–1 and a category can flip to a tie', async () => {
    await openGuide();
    const h2h = section('Head-to-head categories: win the week category by category');
    expect(within(h2h).getByText('This week: 6–3–1')).toBeInTheDocument();
    fireEvent.change(within(h2h).getByLabelText('Your team: Home runs this week'), { target: { value: '11' } });
    expect(within(h2h).getByText('This week: 6–2–2')).toBeInTheDocument();
  });

  it('points calculator: labelled as educational, weights are editable and resettable', async () => {
    await openGuide();
    const pts = section('Head-to-head points: every stat has a weight');
    expect(within(pts).getByText('Educational arithmetic, not a projection')).toBeInTheDocument();
    const total = () => within(pts).getByRole('row', { name: /Total points/ });
    expect(total()).toHaveTextContent('1216.1');
    fireEvent.change(within(pts).getByLabelText('Home runs: points each'), { target: { value: '4' } });
    expect(total()).toHaveTextContent('1056.1');
    fireEvent.click(within(pts).getByRole('button', { name: 'Reset to Yahoo defaults' }));
    expect(total()).toHaveTextContent('1216.1');
    fireEvent.click(within(pts).getByRole('radio', { name: 'Hypothetical pitcher' }));
    expect(total()).toHaveTextContent('685.2');
    expect(within(pts).getByText(/180 innings \(540 outs\), ERA 3\.50 and WHIP 1\.17/)).toBeInTheDocument();
    fireEvent.change(within(pts).getByLabelText('Strikeouts: points each'), { target: { value: '1' } });
    expect(total()).toHaveTextContent('325.2');
  });

  it('lists its sources as external links', async () => {
    await openGuide();
    const src = section('Sources');
    for (const s of FORMAT_SOURCES) {
      const a = within(src).getByRole('link', { name: s.label });
      expect(a).toHaveAttribute('href', s.url);
      expect(a).toHaveAttribute('rel', 'noopener noreferrer');
    }
  });
});

describe('the four-of-ten scope note appears across the site and links to the guide', () => {
  for (const [name, hash] of [
    ['Home', '#/'],
    ['Fantasy Results', '#/fantasy-results'],
    ['How It Works', '#/how-it-works'],
  ] as const) {
    it(name, async () => {
      window.location.hash = hash;
      render(<App />);
      expect(await screen.findByText(new RegExp(COVERAGE_SENTENCE.slice(0, 40)), {}, T)).toBeInTheDocument();
      expect(screen.getAllByRole('link', { name: /How fantasy baseball works/ })[0]).toHaveAttribute('href', GUIDE);
    });
  }

  it('Explore Metrics (fantasy categories)', async () => {
    window.location.hash = '#/explore?group=fantasy&target=hr';
    render(<App />);
    expect(await screen.findByText(/four of the ten standard 5×5 categories forecast directly/, {}, T)).toBeInTheDocument();
    expect(within(document.querySelector('main') as HTMLElement).getByRole('link', { name: 'How fantasy baseball works' })).toHaveAttribute('href', GUIDE);
  });
});
