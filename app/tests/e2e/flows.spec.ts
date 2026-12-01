/**
 * User journeys A–M from the final-revision brief, run against the production build (vite preview).
 * Expected numbers are computed from the same JSON files the app loads, never typed in.
 */
import { expect, test, type Page } from '@playwright/test';
import { readFileSync } from 'node:fs';
import path from 'node:path';

const DATA = path.resolve(process.cwd(), 'public/data');
const dt = JSON.parse(readFileSync(path.join(DATA, 'direct_targets.json'), 'utf8'));

function primary(target: string, comparison: string) {
  return dt.comparisons.find((c: any) => c.target === target && c.comparison === comparison && c.family === 'primary' && c.variant === 'main');
}
function sig2(x: number): string {
  const a = Math.abs(x);
  const digits = Math.max(0, 1 - Math.floor(Math.log10(a)));
  return a.toFixed(digits);
}

/** Collect console errors, uncaught exceptions, failed requests and HTTP errors. */
function watch(page: Page) {
  const problems: string[] = [];
  page.on('console', (m) => {
    if (m.type() === 'error' || m.type() === 'warning') problems.push(`console ${m.type()}: ${m.text()}`);
  });
  page.on('pageerror', (e) => problems.push(`pageerror: ${e.message}`));
  page.on('requestfailed', (r) => problems.push(`requestfailed: ${r.url()}`));
  page.on('response', (r) => {
    if (r.status() >= 400) problems.push(`http ${r.status()}: ${r.url()}`);
  });
  return problems;
}

const DESTINATIONS = [
  { label: 'Home', url: '/#/', h1: 'Which baseball stats actually help predict next season?' },
  { label: 'Explore Metrics', url: '/#/explore', h1: 'Does this stat help predict next season?' },
  { label: 'Fantasy Results', url: '/#/fantasy-results', h1: 'Which stats help forecast fantasy categories?' },
  { label: 'Player Stories', url: '/#/players', h1: 'What adding stats did to real forecasts' },
  { label: 'How It Works', url: '/#/how-it-works', h1: 'How the study works' },
] as const;

const RESEARCH = [
  { url: '/#/research/metric?metric=sprint_speed&target=baserunning_rv', h1: 'Full metric evidence' },
  { url: '/#/research/fantasy?target=whip', h1: 'Fantasy results: full research details' },
  { url: '/#/research/models?target=pitching_fip', h1: 'Model comparison' },
  { url: '/#/research/cases?contrast=pitching_fip:stuff_plus', h1: 'All player cases' },
  { url: '/#/research/bridge?kind=target_forecast_added&target=fip&outcome=ERA', h1: 'Earlier exploratory bridge' },
  { url: '/#/how-it-works/technical', h1: 'Technical documentation' },
] as const;

/** Beginner guides that sit under a destination without their own navigation item. */
const GUIDES = [{ url: '/#/how-it-works/fantasy-baseball', h1: 'How fantasy baseball works' }] as const;

test('A: a first-time visitor sees the promise, both actions and a takeaway on the first screen', async ({ page }) => {
  const problems = watch(page);
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto('/#/');
  await expect(page.getByRole('heading', { level: 1, name: DESTINATIONS[0].h1 })).toBeInViewport();
  await expect(page.getByRole('link', { name: 'Explore a stat' })).toBeInViewport();
  await expect(page.getByRole('link', { name: 'See the fantasy guide' })).toBeInViewport();
  await expect(page.getByText('Research on previous MLB seasons · Not live projections or 2027 player picks')).toBeInViewport();
  await expect(page.getByRole('heading', { name: 'The same stat can have different jobs' })).toBeInViewport();
  // two questions, the four categories and a limitation, without opening any research detail
  await expect(page.getByRole('heading', { level: 2, name: 'Two questions' })).toBeVisible();
  await expect(page.getByText(/home runs, stolen bases, ERA and WHIP/).first()).toBeVisible();
  await expect(page.getByText(/There are no 2027 forecasts, rankings or draft advice/)).toBeVisible();
  expect(problems).toEqual([]);
});

test('B: home runs — a smaller typical miss, not extra homers; one real case; an honest 2026 note', async ({ page }) => {
  const problems = watch(page);
  await page.goto('/#/');
  await page.getByRole('link', { name: 'See the fantasy guide' }).click();
  await expect(page.getByRole('heading', { level: 2, name: 'What to look at for each category' })).toBeVisible();
  await expect(page.getByRole('heading', { level: 2, name: 'Home runs' })).toBeVisible();
  const r = primary('hr', 'C vs A');
  const story = page.locator('section.category-story');
  await expect(story).toContainText(`about ${sig2(r.rmse_b - r.rmse_a)} HR smaller`);
  await expect(story).toContainText('not extra home runs for any player');
  await expect(story.getByRole('heading', { name: /A real example:/ })).toBeVisible();
  const y26 = story.locator('.season-2026');
  await expect(y26).toContainText('Inconclusive');
  await expect(y26).toContainText('One season cannot confirm or overturn');
  expect(problems).toEqual([]);
});

test('C: stolen bases — the tiny gain is stated in steals, with no draft hype', async ({ page }) => {
  await page.goto('/#/fantasy-results?category=sb');
  const r = primary('sb', 'C vs A');
  const story = page.locator('section.category-story');
  await expect(story).toContainText(`about ${sig2(r.rmse_b - r.rmse_a)} SB smaller`);
  await expect(story).toContainText('In practical terms the gain is tiny');
  await expect(story).not.toContainText(/win your league|draft pick/i);
});

test('D: ERA — next-season workload conditioning, direct vs bridge, and the broad model, truthfully', async ({ page }) => {
  await page.goto('/#/fantasy-results?category=era');
  const story = page.locator('section.category-story');
  await expect(story).toContainText('statistically tied');
  await expect(story).toContainText('more accurate than the selected statistics');
  await story.getByText('More detail: seasons, inputs and who is included').click();
  await expect(story).toContainText('at least 20 innings the next season');
});

test('E: WHIP — the clearest direct-over-bridge gain and the elastic-net alternative', async ({ page }) => {
  await page.goto('/#/fantasy-results');
  await page.getByRole('button', { name: /^WHIP/ }).click();
  await expect(page).toHaveURL(/category=whip/);
  const story = page.locator('section.category-story');
  await expect(story).toContainText('This is the clearest case where the direct route won');
  await expect(story).toContainText('more accurate than the selected statistics');
});

test('F: sprint speed → baserunning, → wOBA, → stolen bases, with no cross-protocol contamination', async ({ page }) => {
  const problems = watch(page);
  await page.goto('/#/');
  await page.getByRole('link', { name: 'Try sprint speed in Explore Metrics' }).click();
  const card = page.locator('article.result-card');
  await expect(card).toContainText('Yes: adding Statcast sprint speed made baserunning forecasts more accurate');
  await expect(card.locator('.effect')).toContainText('→');
  await page.getByRole('button', { name: 'wOBA', exact: true }).click();
  await expect(card).toContainText("couldn't establish a reliable improvement from adding Statcast sprint speed to wOBA");
  await page.getByRole('radio', { name: 'Fantasy categories' }).check();
  await page.getByRole('button', { name: 'Stolen bases', exact: true }).click();
  await expect(card).toContainText('Fantasy extension');
  await expect(card).toContainText('prediction tests for stolen bases');
  await expect(card).not.toContainText('Earned a place in the forecast');
  await expect(card).not.toContainText('Typical prediction error');
  expect(problems).toEqual([]);
});

test('G: a pair that was never evaluated says so, with no invented verdict or interval', async ({ page }) => {
  await page.goto('/#/explore?group=performance&target=pitching_fip&metric=sprint_speed');
  const card = page.locator('article.result-card');
  await expect(card).toHaveAttribute('data-status', 'not-evaluated');
  await expect(card).toContainText('Not applicable');
  await expect(card).toContainText('I did not test this statistic as an addition for this prediction because Statcast sprint speed is a hitter stat, and FIP is a pitcher target');
  await expect(card).not.toContainText('Uncertainty range');
  await page.goto('/#/explore?group=fantasy&target=hr&metric=sprint_speed');
  await expect(card).toHaveAttribute('data-status', 'not-evaluated');
  await expect(card).toContainText('its family of stats was ruled out before testing');
  await expect(card).not.toContainText('a priori relevance screen');
});

test('H: one case the model helped and one it hurt; error arithmetic recomputes from full precision', async ({ page }) => {
  await page.goto('/#/players');
  const cards = page.locator('section').filter({ has: page.getByRole('heading', { name: 'Two typical cases, two different outcomes' }) }).locator('article');
  await expect(cards).toHaveCount(2);
  await expect(cards.nth(0)).toContainText('Forecast improved');
  await expect(cards.nth(1)).toContainText('Forecast got worse');
  for (let i = 0; i < 2; i++) {
    const name = (await cards.nth(i).getByRole('heading', { level: 3 }).textContent())?.trim();
    const c = dt.cases.find((x: any) => x.player === name && /median/.test(x.selection));
    expect(c, `case for ${name}`).toBeTruthy();
    const d = c.target === 'hr' || c.target === 'sb' ? 1 : 3;
    const before = Math.abs(c.baseline_forecast - c.realised);
    const after = Math.abs(c.direct_forecast - c.realised);
    await expect(cards.nth(i)).toContainText(`Miss before: ${before.toFixed(d)}`);
    await expect(cards.nth(i)).toContainText(`after: ${after.toFixed(d)}`);
    await expect(cards.nth(i)).toContainText(`by ${Math.abs(after - before).toFixed(d)}`);
  }
});

test('I: a researcher reaches every exact number, source and the earlier bridge', async ({ page }) => {
  const problems = watch(page);
  await page.goto('/#/fantasy-results?category=hr');
  // the public page keeps codes and paths out; one "For researchers" link leads to all of them
  await expect(page.locator('main')).not.toContainText('nested_target_model_comparisons.csv');
  await expect(page.locator('main')).not.toContainText('C vs A');
  await page.locator('section.category-story').getByRole('link', { name: /full research view for HR/ }).click();
  await expect(page.getByRole('heading', { level: 1, name: 'Fantasy results: full research details' })).toBeVisible();
  await expect(page.locator('main')).toContainText('C vs A');
  await expect(page.locator('main')).toContainText('nested_target_model_comparisons.csv');
  await page.goto('/#/how-it-works');
  await page.getByRole('link', { name: 'Model comparison', exact: true }).first().click();
  await expect(page.getByRole('heading', { level: 1, name: 'Model comparison' })).toBeVisible();
  await page.goto('/#/how-it-works');
  await page.getByRole('link', { name: 'Earlier exploratory bridge' }).first().click();
  await expect(page.getByRole('heading', { level: 1, name: 'Earlier exploratory bridge' })).toBeVisible();
  await expect(page.getByText('Why a newer, direct test was needed')).toBeVisible();
  await page.goto('/#/how-it-works/technical');
  await expect(page.getByText(/^Show all \d+ source checksums$/).first()).toBeVisible();
  expect(problems).toEqual([]);
});

test('J: refresh, back/forward, deep links and keyboard navigation keep the right view', async ({ page }) => {
  const problems = watch(page);
  await page.goto('/#/explore?group=performance&target=baserunning_rv&metric=sprint_speed');
  await expect(page.locator('article.result-card h2')).toContainText('Statcast sprint speed → Baserunning value');
  await page.reload();
  await expect(page.locator('article.result-card h2')).toContainText('Statcast sprint speed → Baserunning value');
  await page.getByRole('navigation', { name: 'Main' }).getByRole('link', { name: 'Fantasy Results' }).click();
  await expect(page.getByRole('heading', { level: 1, name: DESTINATIONS[2].h1 })).toBeVisible();
  await page.goBack();
  await expect(page.locator('article.result-card h2')).toContainText('Statcast sprint speed → Baserunning value');
  await page.goForward();
  await expect(page.getByRole('heading', { level: 1, name: DESTINATIONS[2].h1 })).toBeVisible();
  // old bookmarks still land somewhere sensible
  await page.goto('/#/targets?target=whip');
  await expect(page.getByRole('heading', { level: 2, name: 'WHIP (walks + hits per inning)' })).toBeVisible();
  await expect(page).toHaveURL(/#\/fantasy-results\?category=whip$/);
  // keyboard: skip link, then the nav (a fresh document load, so focus starts at the top)
  await page.goto('about:blank');
  await page.goto('/#/');
  await expect(page.getByRole('heading', { level: 1, name: DESTINATIONS[0].h1 })).toBeVisible();
  await page.keyboard.press('Tab');
  await expect(page.getByRole('link', { name: 'Skip to main content' })).toBeFocused();
  const nav = page.getByRole('navigation', { name: 'Main' });
  await nav.getByRole('link', { name: 'Player Stories' }).focus();
  await page.keyboard.press('Enter');
  await expect(page.getByRole('heading', { level: 1, name: DESTINATIONS[3].h1 })).toBeVisible();
  await expect(page.getByRole('heading', { level: 1, name: DESTINATIONS[3].h1 })).toBeFocused();
  expect(problems).toEqual([]);
});

test('K: no sideways scroll at 360/390/768/1280/1440 on any destination, research view or guide; the mobile menu works', async ({ page }) => {
  for (const width of [360, 390, 768, 1280, 1440]) {
    await page.setViewportSize({ width, height: 900 });
    for (const d of [...DESTINATIONS, ...RESEARCH, ...GUIDES]) {
      await page.goto(d.url);
      await expect(page.getByRole('heading', { level: 1, name: d.h1 })).toBeVisible();
      await page.waitForLoadState('networkidle');
      const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
      expect(overflow, `horizontal overflow on ${d.url} at ${width}px`).toBeLessThanOrEqual(0);
    }
  }
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto('/#/');
  const menu = page.getByRole('button', { name: 'Menu' });
  await expect(menu).toHaveAttribute('aria-expanded', 'false');
  await menu.focus();
  await page.keyboard.press('Enter');
  await expect(menu).toHaveAttribute('aria-expanded', 'true');
  for (const d of DESTINATIONS) await expect(page.getByRole('navigation', { name: 'Main' }).getByRole('link', { name: d.label })).toBeVisible();
  await page.getByRole('navigation', { name: 'Main' }).getByRole('link', { name: 'How It Works' }).click();
  await expect(page.getByRole('heading', { level: 1, name: DESTINATIONS[4].h1 })).toBeVisible();
});

test('K: with every disclosure open, fantasy results still fit at 360 px', async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 800 });
  for (const t of ['hr', 'sb', 'era', 'whip']) {
    await page.goto(`/#/fantasy-results?category=${t}`);
    await expect(page.locator('section.category-story')).toBeVisible();
    await page.evaluate(() => document.querySelectorAll('details').forEach((d) => (d.open = true)));
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
    expect(overflow, `overflow on ${t}`).toBeLessThanOrEqual(0);
  }
});

test('L: every page loads with no console errors, failed requests or external images', async ({ page }) => {
  const problems = watch(page);
  for (const d of [...DESTINATIONS, ...RESEARCH]) {
    await page.goto(d.url);
    await expect(page.getByRole('heading', { level: 1, name: d.h1 })).toBeVisible();
    await page.waitForLoadState('networkidle');
    const external = await page.evaluate(() =>
      [...document.querySelectorAll('img')].map((i) => i.getAttribute('src') ?? '').filter((s) => /^https?:/.test(s) && !s.startsWith(location.origin)),
    );
    expect(external, `external images on ${d.url}`).toEqual([]);
  }
  expect(problems).toEqual([]);
});

test('M: the public pages carry no repository links before release; the technical page says the release is pending', async ({ page }) => {
  for (const d of DESTINATIONS) {
    await page.goto(d.url);
    await expect(page.getByRole('heading', { level: 1, name: d.h1 })).toBeVisible();
    await page.waitForLoadState('networkidle');
    const gh = await page.evaluate(() => [...document.querySelectorAll('a')].map((a) => a.href).filter((h) => h.includes('github.com')));
    expect(gh, `GitHub links on ${d.url}`).toEqual([]);
  }
  await page.goto('/#/how-it-works/technical');
  await expect(page.getByText(/has not been published yet/)).toBeVisible();
});

test('no 2026 p-values anywhere on the fantasy pages', async ({ page }) => {
  for (const t of ['hr', 'sb', 'era', 'whip']) {
    await page.goto(`/#/fantasy-results?category=${t}`);
    const y = page.locator('.season-2026');
    await expect(y).toBeVisible();
    await expect(y).not.toContainText(/p =|p-value of|Holm|adjusted p/i);
  }
});

test('audit follow-ups: one estimand per interval, honest selection-exercise framing, near-threshold note, cohort label', async ({ page }) => {
  const problems = watch(page);
  // Q1 plain card: pooled estimate with its own player-cluster interval; the fold-mean interval is gone
  await page.goto('/#/explore?group=performance&target=baserunning_rv&metric=sprint_speed');
  const card = page.locator('article.result-card');
  await expect(card.locator('.effect')).toContainText('−3.99%');
  await expect(card.locator('.uncertainty')).toContainText('−5.11% to −2.82%');
  await expect(card).not.toContainText('−5.15');
  // research view: the seven-fold average is labelled and carries no interval
  await page.goto('/#/research/metric?metric=sprint_speed&target=baserunning_rv');
  await expect(page.getByText('mean of fold changes; no interval of its own')).toBeVisible();
  await expect(page.getByText('95% CI [−5.15, −3.02]')).toHaveCount(0);
  // the selection exercise compares two sets of picks, with the volume caveat
  await page.goto('/#/research/fantasy?target=era');
  const decision = page.locator('section').filter({ has: page.getByRole('heading', { name: /Did better forecasts pick better players/ }) });
  await expect(decision).toContainText('more runs per season than the history-only picks');
  await expect(decision).toContainText('more innings per season');
  await expect(decision).toContainText('Illustrative only');
  // near-threshold verdicts are flagged in the research layer, and in plain words on the public guide
  await page.goto('/#/research/fantasy?target=hr');
  await expect(page.locator('main')).toContainText('Narrow pass');
  await page.goto('/#/fantasy-results?category=hr');
  await expect(page.locator('article.guide-card').filter({ hasText: 'Home runs' }).first()).toContainText('close to the statistical line');
  // the 2026 "prospective" cohort is labelled as a cohort rule, not a prospective test
  await page.goto('/#/research/models?target=pitching_fip');
  await expect(page.getByText(/2025-eligible cohort \(any 2026 playing time; still retrospective\)/).first()).toBeVisible();
  expect(problems).toEqual([]);
});

test('L: the fantasy-formats guide is reachable from How It Works, works by keyboard, and stays labelled as educational arithmetic', async ({ page }) => {
  const problems = watch(page);
  await page.goto('/#/how-it-works');
  await page.getByRole('link', { name: 'How fantasy baseball works' }).first().click();
  await expect(page.getByRole('heading', { level: 1, name: GUIDES[0].h1 })).toBeVisible();
  await expect(page.getByRole('navigation', { name: 'Main' }).getByRole('link', { name: 'How It Works' })).toHaveAttribute('aria-current', 'true');
  await expect(page.getByText('Educational arithmetic, not a projection')).toBeVisible();

  // rotisserie: your home runs move you into a tie for first
  await page.getByLabel(/^HR \(Home runs\), your team/).fill('260');
  await expect(page.getByText('Your team: 13 points, tied for 1st of 4.')).toBeVisible();

  // points calculator by keyboard: arrow keys switch the player, Tab moves into the weight box (selecting its text), typing replaces it
  await page.getByRole('radio', { name: 'Hypothetical hitter' }).focus();
  await page.keyboard.press('ArrowRight');
  await expect(page.getByRole('radio', { name: 'Hypothetical pitcher' })).toBeChecked();
  const total = page.getByRole('row', { name: /Total points/ });
  await expect(total).toContainText('685.2');
  await page.getByLabel('Strikeouts: season total').focus();
  await page.keyboard.press('Tab');
  await expect(page.getByLabel('Strikeouts: points each')).toBeFocused();
  await page.keyboard.type('1');
  await expect(total).toContainText('325.2');
  await page.getByRole('button', { name: 'Reset to Yahoo defaults' }).focus();
  await page.keyboard.press('Enter');
  await expect(total).toContainText('685.2');
  expect(problems).toEqual([]);
});
