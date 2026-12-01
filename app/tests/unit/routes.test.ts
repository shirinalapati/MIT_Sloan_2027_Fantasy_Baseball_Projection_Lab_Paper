import { describe, expect, it } from 'vitest';
import { parseHash } from '../../src/router';
import { KNOWN_PATHS, NAV, RESEARCH_VIEWS, ROUTES, legacyRedirect, navSectionFor } from '../../src/lib/routes';

const redirect = (hash: string) => legacyRedirect(parseHash(hash));

describe('route table', () => {
  it('has at most five primary destinations, in the agreed order', () => {
    expect(NAV.map((n) => n.label)).toEqual(['Home', 'Explore Metrics', 'Fantasy Results', 'Player Stories', 'How It Works']);
    expect(NAV.length).toBeLessThanOrEqual(5);
  });

  it('every research view has a parent destination and a known path', () => {
    for (const v of RESEARCH_VIEWS) {
      expect(KNOWN_PATHS).toContain(v.path);
      expect(NAV.map((n) => n.path)).toContain(v.parent);
      expect(navSectionFor(v.path)).not.toBeNull();
    }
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

  it('the old Fantasy Linkage tab becomes the earlier exploratory bridge, keeping its query', () => {
    expect(redirect('#/fantasy?kind=target_forecast_added&target=fip&outcome=ERA')).toBe(
      `#${ROUTES.bridge}?kind=target_forecast_added&target=fip&outcome=ERA`,
    );
  });

  it('casebook, models and methods keep their queries on the research views', () => {
    expect(redirect('#/casebook?contrast=pitching_fip:stuff_plus')).toBe(`#${ROUTES.cases}?contrast=pitching_fip%3Astuff_plus`);
    expect(redirect('#/models?target=pitching_fip')).toBe(`#${ROUTES.models}?target=pitching_fip`);
    expect(redirect('#/methods')).toBe(`#${ROUTES.technical}`);
  });

  it('the retired Value Lab lands on How It Works with an explanation', () => {
    expect(redirect('#/value-lab')).toBe(`#${ROUTES.how}?retired=value-lab`);
  });
});
