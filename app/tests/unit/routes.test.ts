import { describe, expect, it } from 'vitest';
import { parseHash } from '../../src/router';
import { KNOWN_PATHS, NAV, ROUTES, legacyRedirect, navSectionFor } from '../../src/lib/routes';

const redirect = (hash: string) => legacyRedirect(parseHash(hash));

describe('route table', () => {
  it('has at most five primary destinations, in the agreed order', () => {
    expect(NAV.map((n) => n.label)).toEqual(['Home', 'Explore Metrics', 'Fantasy Results', 'Player Stories', 'How It Works']);
    expect(NAV.length).toBeLessThanOrEqual(5);
  });

  it('the beginner guide sits under How It Works', () => {
    expect(navSectionFor(ROUTES.fantasyBasics)).toBe(ROUTES.how);
  });

  it('current routes are never redirected', () => {
    for (const p of KNOWN_PATHS) expect(redirect(`#${p}`)).toBeNull();
  });
});

describe('legacy redirects keep old bookmarks working', () => {
  it('old Metric Explorer deep links open the new Explore page on the same pair', () => {
    expect(redirect('#/explorer?metric=sprint_speed&target=baserunning_rv')).toBe(
      `#${ROUTES.explore}?group=performance&target=baserunning_rv&metric=sprint_speed`,
    );
    expect(redirect('#/explorer?metric=sprint_speed&target=sb')).toBe(`#${ROUTES.explore}?group=fantasy&target=sb&metric=sprint_speed`);
    expect(redirect('#/explorer')).toBe(`#${ROUTES.explore}`);
  });

  it('old Fantasy Targets links open Fantasy Results on the same category', () => {
    expect(redirect('#/targets?target=whip')).toBe(`#${ROUTES.results}?category=whip`);
    expect(redirect('#/targets')).toBe(`#${ROUTES.results}`);
  });

  it('removed research views and their old routes open the matching main page', () => {
    expect(redirect('#/research/metric?metric=sprint_speed&target=sb')).toBe(`#${ROUTES.explore}?group=fantasy&target=sb&metric=sprint_speed`);
    expect(redirect('#/research/fantasy?target=whip')).toBe(`#${ROUTES.results}?category=whip`);
    for (const h of ['#/research/bridge', '#/fantasy?kind=x']) expect(redirect(h)).toBe(`#${ROUTES.results}`);
    for (const h of ['#/research/cases', '#/casebook']) expect(redirect(h)).toBe(`#${ROUTES.players}`);
    for (const h of ['#/research/models', '#/models', '#/methods', '#/how-it-works/technical']) expect(redirect(h)).toBe(`#${ROUTES.how}`);
  });

  it('the retired Value Lab lands on How It Works with an explanation', () => {
    expect(redirect('#/value-lab')).toBe(`#${ROUTES.how}?retired=value-lab`);
  });
});
