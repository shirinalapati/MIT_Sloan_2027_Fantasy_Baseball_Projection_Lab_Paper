import { beforeEach, describe, expect, it } from 'vitest';
import { render, screen, within } from '@testing-library/react';
import App from '../../src/App';
import { clearDataCache } from '../../src/data/load';
import type { DirectTargets, Metric, Target } from '../../src/data/schemas';
import { installDataFetch, readData } from '../helpers/data';

const T = { timeout: 15000 };

beforeEach(() => {
  clearDataCache();
  installDataFetch();
  window.location.hash = '#/';
});

describe('Home: two-question entrance', () => {
  it('offers both questions above the existing content, with working links and counts from the data', async () => {
    render(<App />);
    const heading = await screen.findByRole('heading', { level: 2, name: 'Two questions' }, T);
    const section = heading.closest('section') as HTMLElement;

    const q1 = within(section)
      .getByRole('heading', { level: 3, name: 'Which metrics help predict underlying baseball performance?' })
      .closest('article') as HTMLElement;
    expect(within(q1).getByRole('link', { name: 'Open the Metric Explorer' })).toHaveAttribute('href', '#/explorer');
    expect(within(q1).getByRole('link', { name: 'Model Comparison' })).toHaveAttribute('href', '#/models');
    const targets = readData<Target[]>('targets');
    const metrics = readData<Metric[]>('metrics');
    const nEval = targets.reduce((s, t) => s + t.n_candidates, 0);
    expect(
      await within(q1).findByText(new RegExp(`${metrics.length} public metrics.*${nEval} metric × target evaluations`), {}, T),
    ).toBeInTheDocument();

    const q2 = within(section)
      .getByRole('heading', { level: 3, name: 'Which metrics help predict what fantasy leagues actually score?' })
      .closest('article') as HTMLElement;
    expect(within(q2).getByRole('link', { name: 'Open Fantasy Targets' })).toHaveAttribute('href', '#/targets');
    const dt = readData<DirectTargets>('direct_targets');
    expect(
      await within(q2).findByText(new RegExp(`${dt.meta.n_new_evaluations} new evaluations, counted separately`), {}, T),
    ).toBeInTheDocument();

    // the 30-second version: asked, surprised, proven / not proven
    const thirty = await within(section).findByRole('heading', { name: 'The 30-second version' }, T);
    const card = thirty.closest('.card') as HTMLElement;
    expect(within(card).getByText(/2026 did not confirm/)).toBeInTheDocument();
    expect(within(card).getByText('No 2027 forecasts are published.')).toBeInTheDocument();
    expect(within(card).getByText(/Retrospective evidence only/)).toBeInTheDocument();

    // the existing Home content is still there, below the entrance
    const asks = screen.getByRole('heading', { level: 2, name: 'What the study asks' });
    expect(section.compareDocumentPosition(asks) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
  });
});
