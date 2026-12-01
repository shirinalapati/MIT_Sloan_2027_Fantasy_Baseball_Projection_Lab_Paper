import { Suspense, lazy, useEffect, useRef, useState } from 'react';
import { hrefFor, useRoute } from './router';
import { LogoMark, MenuIcon } from './components/Icons';
import { ThemeControl, useTheme } from './components/ThemeControl';
import Home from './pages/Home';
import { NAV, ROUTES, legacyRedirect, navSectionFor } from './lib/routes';

// Primary destinations
const ExploreMetrics = lazy(() => import('./pages/ExploreMetrics'));
const FantasyResults = lazy(() => import('./pages/FantasyResults'));
const PlayerStories = lazy(() => import('./pages/PlayerStories'));
const HowItWorks = lazy(() => import('./pages/HowItWorks'));
// Beginner guide under How It Works (not in the main navigation)
const FantasyBasics = lazy(() => import('./pages/FantasyBasics'));
// Research views (not in the main navigation)
const MetricEvidence = lazy(() => import('./pages/Explorer'));
const FantasyDetails = lazy(() => import('./pages/Targets'));
const Bridge = lazy(() => import('./pages/Fantasy'));
const AllCases = lazy(() => import('./pages/Casebook'));
const Models = lazy(() => import('./pages/Models'));
const Technical = lazy(() => import('./pages/Methods'));

export { NAV };

function NotFound() {
  return (
    <div className="page-head">
      <h1 id="page-title" tabIndex={-1}>
        Page not found
      </h1>
      <p>
        That address does not match a page in this lab. <a href={hrefFor(ROUTES.home)}>Go to the home page</a>.
      </p>
    </div>
  );
}

function Page({ path }: { path: string }) {
  switch (path) {
    case ROUTES.home:
      return <Home />;
    case ROUTES.explore:
      return <ExploreMetrics />;
    case ROUTES.results:
      return <FantasyResults />;
    case ROUTES.players:
      return <PlayerStories />;
    case ROUTES.how:
      return <HowItWorks />;
    case ROUTES.fantasyBasics:
      return <FantasyBasics />;
    case ROUTES.metricDetails:
      return <MetricEvidence />;
    case ROUTES.fantasyDetails:
      return <FantasyDetails />;
    case ROUTES.bridge:
      return <Bridge />;
    case ROUTES.cases:
      return <AllCases />;
    case ROUTES.models:
      return <Models />;
    case ROUTES.technical:
      return <Technical />;
    default:
      return <NotFound />;
  }
}

export default function App() {
  const route = useRoute();
  const [theme, setTheme] = useTheme();
  const [menuOpen, setMenuOpen] = useState(false);
  const firstPath = useRef(true);
  const redirect = legacyRedirect(route);

  // Old bookmarks: replace the hash in place (no extra history entry), then re-render on the new route.
  useEffect(() => {
    if (!redirect) return;
    window.history.replaceState(window.history.state, '', redirect);
    window.dispatchEvent(new Event('fpl:routechange'));
  }, [redirect]);

  useEffect(() => {
    setMenuOpen(false);
    if (firstPath.current) {
      firstPath.current = false;
      return;
    }
    window.scrollTo(0, 0);
    // Move focus to the new page's heading once it renders (pages may be lazy-loaded).
    let tries = 0;
    const id = window.setInterval(() => {
      const h = document.getElementById('page-title');
      if (h || tries++ > 40) {
        window.clearInterval(id);
        h?.focus({ preventScroll: true });
      }
    }, 50);
    return () => window.clearInterval(id);
  }, [route.path]);

  const section = navSectionFor(route.path);

  return (
    <>
      <a
        className="skip-link"
        href="#main"
        onClick={(e) => {
          e.preventDefault();
          document.getElementById('main')?.focus();
        }}
      >
        Skip to main content
      </a>
      <header className="site-header">
        <div className="header-inner">
          <div className="brand-row">
            <a className="brand" href={hrefFor(ROUTES.home)}>
              <LogoMark />
              <span>
                <span className="brand-name">Fantasy Projection Lab</span>
                <span className="brand-sub">Research companion to Paper ID 18</span>
              </span>
            </a>
            <div className="header-tools">
              <ThemeControl theme={theme} onChange={setTheme} className="theme-control-desktop" />
              <button
                type="button"
                className="btn menu-button"
                aria-expanded={menuOpen}
                aria-controls="main-nav"
                onClick={() => setMenuOpen((o) => !o)}
              >
                <MenuIcon />
                Menu
              </button>
            </div>
          </div>
          <nav id="main-nav" className={`main-nav${menuOpen ? ' open' : ''}`} aria-label="Main">
            <ul>
              {NAV.map((n) => {
                const exact = route.path === n.path;
                const inSection = !exact && section === n.path;
                return (
                  <li key={n.path}>
                    <a
                      href={hrefFor(n.path)}
                      aria-current={exact ? 'page' : inSection ? 'true' : undefined}
                      className={inSection ? 'in-section' : undefined}
                      onClick={() => setMenuOpen(false)}
                    >
                      {n.label}
                    </a>
                  </li>
                );
              })}
            </ul>
            <ThemeControl theme={theme} onChange={setTheme} className="theme-control-mobile" />
          </nav>
        </div>
      </header>
      <main id="main" tabIndex={-1}>
        <Suspense
          fallback={
            <p className="loading" role="status">
              Loading page…
            </p>
          }
        >
          {redirect ? (
            <p className="loading" role="status">
              Opening the updated page…
            </p>
          ) : (
            <Page path={route.path} />
          )}
        </Suspense>
      </main>
      <footer className="site-footer">
        <div className="footer-inner">
          <p>
            <strong>Fantasy Projection Lab</strong> · research companion to Paper ID 18, <em>One Metric, Different Jobs</em> (MIT Sloan Sports Analytics
            Conference 2027, Baseball track). Research on past MLB seasons; no 2027 forecasts or advice.
          </p>
          <p>
            Shows aggregate research results and a curated set of player examples. MLB Stats API and Baseball Savant data © MLB Advanced Media;
            Baseball-Reference WAR © Sports Reference.
          </p>
          <p className="footer-links">
            <a href={hrefFor(ROUTES.how)}>How it works</a> · <a href={hrefFor(ROUTES.technical)}>Technical documentation</a> ·{' '}
            <a href={hrefFor(ROUTES.models)}>Model comparison</a> · <a href={hrefFor(ROUTES.bridge)}>Earlier exploratory bridge</a> ·{' '}
            <a href={hrefFor(ROUTES.cases)}>All player cases</a>
          </p>
        </div>
      </footer>
    </>
  );
}
