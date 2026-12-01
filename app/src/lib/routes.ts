/**
 * Route table for the public site: five primary destinations, one beginner guide, and redirects that keep every pre-redesign bookmark working (hash routing, so a refresh on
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
} as const;

export type RoutePath = (typeof ROUTES)[keyof typeof ROUTES];

/** The five primary destinations, in navigation order. `section` lists sub-pages that belong to each. */
export const NAV = [
  { path: ROUTES.home, label: 'Home', section: [] as string[] },
  { path: ROUTES.explore, label: 'Explore Metrics', section: [] as string[] },
  { path: ROUTES.results, label: 'Fantasy Results', section: [] as string[] },
  { path: ROUTES.players, label: 'Player Stories', section: [] as string[] },
  { path: ROUTES.how, label: 'How It Works', section: [ROUTES.fantasyBasics] as string[] },
] as const;

export const KNOWN_PATHS: readonly string[] = Object.values(ROUTES);

/** The navigation entry a path belongs to (exact page or one of its sub-pages). */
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
    case '/explorer':
    case '/research/metric': {
      // Old metric deep links (metric + target) open Explore Metrics on the same pair.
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
    case '/targets':
    case '/research/fantasy': {
      const out = new URLSearchParams();
      const t = p.get('target') ?? p.get('category');
      if (t && DIRECT_IDS.includes(t)) out.set('category', t);
      return withParams(ROUTES.results, out);
    }
    case '/fantasy':
    case '/research/bridge':
      return withParams(ROUTES.results, new URLSearchParams());
    case '/casebook':
    case '/research/cases':
      return withParams(ROUTES.players, new URLSearchParams());
    case '/models':
    case '/research/models':
    case '/methods':
    case '/how-it-works/technical':
      return withParams(ROUTES.how, new URLSearchParams());
    case '/value-lab':
      return withParams(ROUTES.how, new URLSearchParams({ retired: 'value-lab' }));
    default:
      return null;
  }
}
