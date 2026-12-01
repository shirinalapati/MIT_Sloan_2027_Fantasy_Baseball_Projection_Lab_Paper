import { beforeEach, describe, expect, it } from 'vitest';
import { render, screen, within } from '@testing-library/react';
import App from '../../src/App';
import { clearDataCache } from '../../src/data/load';
import type { DirectTargets, Target } from '../../src/data/schemas';
import { installDataFetch, readData } from '../helpers/data';
import { RESEARCH_VIEWS } from '../../src/lib/routes';

const T = { timeout: 15000 };

beforeEach(() => {
  clearDataCache();
  installDataFetch();
  window.location.hash = '#/how-it-works';
});

describe('How It Works', () => {
  it('shows the four steps, both questions and all ten targets', async () => {
    render(<App />);
    const steps = (await screen.findByRole('heading', { level: 2, name: 'Four steps' }, T)).closest('section') as HTMLElement;
    expect(within(steps).getAllByRole('listitem')).toHaveLength(4);
    const table = await screen.findByRole('table', { name: /six performance targets and the four fantasy categories/ }, T);
    const targets = readData<Target[]>('targets');
    const dt = readData<DirectTargets>('direct_targets');
    expect(within(table).getAllByRole('row')).toHaveLength(1 + targets.length + dt.targets.length);
  });

  it('answers the FAQ and keeps "inconclusive" separate from "useless"', async () => {
    render(<App />);
    const faq = (await screen.findByRole('heading', { level: 2, name: 'Questions people ask' }, T)).closest('section') as HTMLElement;
    for (const q of [
      'Why next season?',
      'Why not 2027 player predictions?',
      'What is a baseline?',
      'What does “not evaluated” mean?',
      'What is a confidence interval?',
      'Why are there disappointing results?',
      'Why no real draft recommendations?',
      'What are the cohort and playing-time restrictions?',
    ])
      expect(within(faq).getByText(q)).toBeInTheDocument();
    expect(screen.getByText(/Not a judgement that the stat is useless/)).toBeInTheDocument();
  });

  it('links every research view, so no evidence is lost', async () => {
    render(<App />);
    const tech = (await screen.findByRole('heading', { level: 2, name: 'Technical research and full evidence' }, T)).closest('section') as HTMLElement;
    for (const v of RESEARCH_VIEWS) expect(within(tech).getByRole('link', { name: v.label })).toHaveAttribute('href', `#${v.path}`);
  });
});
