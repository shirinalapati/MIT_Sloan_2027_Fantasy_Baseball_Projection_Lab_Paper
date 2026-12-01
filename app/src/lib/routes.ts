/**
 * Route table for the public site: five primary destinations, the optional research views behind
 * them, and redirects that keep every pre-redesign bookmark working (hash routing, so a refresh on
 * a static host never 404s).
 */
import type { Route } from '../router';

export const ROUTES = {
  home: '/',
  explore: '/explore',
  results: '/fantasy-results',
  players: '/players',
  how: '/how-it-works',
  // beginner guide to fantasy scoring formats (not in the main navigation; sits under How It Works)
  fantasyBasics: '/how-it-works/fantasy-baseball',
  // research views (not in the main navigation)
  metricDetails: '/research/metric',
  fantasyDetails: '/research/fantasy',
  models: '/research/models',
  bridge: '/research/bridge',
  cases: '/research/cases',
  technical: '/how-it-works/technical',
} as const;

export type RoutePath = (typeof ROUTES)[keyof typeof ROUTES];

/** The five primary destinations, in navigation order. `section` lists the research views that belong to each. */
export const NAV = [
  { path: ROUTES.home, label: 'Home', section: [] as string[] },
  { path: ROUTES.explore, label: 'Explore Metrics', section: [ROUTES.metricDetails] as string[] },
  { path: ROUTES.results, label: 'Fantasy Results', section: [ROUTES.fantasyDetails, ROUTES.bridge] as string[] },
  { path: ROUTES.players, label: 'Player Stories', section: [ROUTES.cases] as string[] },
  { path: ROUTES.how, label: 'How It Works', section: [ROUTES.fantasyBasics, ROUTES.technical, ROUTES.models] as string[] },
] as const;

/** Research views: title shown in links, and the plain-language page each one sits behind. */
export const RESEARCH_VIEWS: Array<{ path: string; label: string; summary: string; parent: string }> = [
  {
    path: ROUTES.metricDetails,
    label: 'Full metric evidence',
    summary: 'Every metric–target result: season-by-season tests, subgroups, nested windows, all candidates for a target.',
    parent: ROUTES.explore,
  },
  {
    path: ROUTES.fantasyDetails,
    label: 'Fantasy results: full research details',
    summary: 'All registered comparisons for HR, SB, ERA and WHIP, sensitivity checks, post hoc amendments, cohorts and attrition.',
    parent: ROUTES.results,
  },
  {
    path: ROUTES.models,
    label: 'Model comparison',
    summary: 'Selected statistics versus history-only models and models using every available statistic (ridge, tuned ridge, elastic net, LightGBM, random forest).',
    parent: ROUTES.how,
  },
  {
    path: ROUTES.cases,
    label: 'All player cases',
    summary: 'All 20 declared fantasy-category cases and the original 420-row performance casebook, with filters.',
    parent: ROUTES.players,
  },
  {
    path: ROUTES.bridge,
    label: 'Earlier exploratory bridge',
    summary: 'The older analysis that fed wOBA, FIP, baserunning, fielding and WAR forecasts into ten fantasy categories.',
    parent: ROUTES.results,
  },
  {
    path: ROUTES.technical,
    label: 'Technical documentation',
    summary: 'Accepted abstract (verbatim), verdict rules, evidence tiers, protocols, data rights and source checksums.',
    parent: ROUTES.how,
  },
];

export const KNOWN_PATHS: readonly string[] = Object.values(ROUTES);

/** The navigation entry a path belongs to (exact page or one of its research views). */
export function navSectionFor(path: string): string | null {
  for (const n of NAV) {
    if (n.path === path) return n.path;
    if (n.section.includes(path)) return n.path;
  }
  return null;
}

const DIRECT_IDS = ['hr', 'sb', 'era', 'whip'];

function withParams(path: string, params: URLSearchParams): string {
  const qs = params.toString();
  return `#${path}${qs ? `?${qs}` : ''}`;
}

/**
 * Pre-redesign routes → their new home. Returns the replacement hash, or null when the route is current.
 * Query parameters are carried over (and renamed where the new page uses a different name).
 */
export function legacyRedirect(route: Route): string | null {
  const p = new URLSearchParams(route.params);
  switch (route.path) {
    case '/explorer': {
      // Old Metric Explorer deep links (metric + target) open the new Explore page on the same pair.
      const target = p.get('target');
      const out = new URLSearchParams();
      if (target) {
        out.set('group', DIRECT_IDS.includes(target) ? 'fantasy' : 'performance');
        out.set('target', target);
      }
      const metric = p.get('metric');
      if (metric) out.set('metric', metric);
      return withParams(ROUTES.explore, out);
    }
    case '/targets': {
      const out = new URLSearchParams();
      const t = p.get('target');
      if (t) out.set('category', t);
      return withParams(ROUTES.results, out);
    }
    case '/fantasy':
      // The old "Fantasy Linkage" tab is now the earlier exploratory bridge (research view).
      return withParams(ROUTES.bridge, p);
    case '/casebook':
      return withParams(ROUTES.cases, p);
    case '/models':
      return withParams(ROUTES.models, p);
    case '/methods':
      return withParams(ROUTES.technical, p);
    case '/value-lab':
      return withParams(ROUTES.how, new URLSearchParams({ retired: 'value-lab' }));
    default:
      return null;
  }
}
