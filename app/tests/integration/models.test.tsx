import { beforeEach, describe, expect, it } from 'vitest';
import { render, screen } from '@testing-library/react';
import App from '../../src/App';
import { clearDataCache } from '../../src/data/load';
import { installDataFetch, readData } from '../helpers/data';
import type { DirectTargets } from '../../src/data/schemas';
import { numberWord, summarizeDirect } from '../../src/lib/direct';

beforeEach(() => {
  clearDataCache();
  installDataFetch();
});

describe('Model Comparison', () => {
  it('FIP: "ADM vs B0 (selection policy lift)" shows ΔRMSE ≈ −7.498% (rendered −7.50%)', async () => {
    window.location.hash = '#/models?target=pitching_fip';
    render(<App />);
    const row = await screen.findByRole('img', { name: /^ADM vs B0 \(selection policy lift\): −7\.50%/ }, { timeout: 15000 });
    expect(row).toBeInTheDocument();
    expect(row.getAttribute('aria-label')).toContain('[−9.38, −5.48]');
    expect(screen.getByText(/The nested-admitted set \(ADM\) was more accurate than the history baseline \(B0\) \(−7\.50%/)).toBeInTheDocument();
    expect(screen.getByText('Directional / exploratory')).toBeInTheDocument();
  });

  it('opens with a takeaways panel for both questions, numbers from the data', async () => {
    window.location.hash = '#/models?target=pitching_fip';
    render(<App />);
    const heading = await screen.findByRole('heading', { level: 2, name: 'Takeaways' }, { timeout: 15000 });
    const panel = heading.closest('section') as HTMLElement;
    expect(panel).toHaveTextContent(/more accurate than the history baseline \(B0\) for \w+ of the six performance targets \(FIP −7\.50%/);
    expect(panel).toHaveTextContent(/A tuned elastic net on every candidate/);
    const s = summarizeDirect(readData<DirectTargets>('direct_targets'));
    expect(panel).toHaveTextContent(
      new RegExp(`Direct admission beat the category-history baseline for ${numberWord(s.cVsA.better.length)} of four categories`),
    );
    expect(panel).toHaveTextContent(/Direct vs bridge: tied for HR, SB and ERA; direct better for WHIP/);
    // the researcher table is still there
    expect(screen.getByRole('img', { name: /^ADM vs B0 \(selection policy lift\): −7\.50%/ })).toBeInTheDocument();
  });
});
