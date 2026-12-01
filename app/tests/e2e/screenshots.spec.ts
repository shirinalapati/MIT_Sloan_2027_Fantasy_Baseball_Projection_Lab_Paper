/** Screenshot evidence for the final review: every public route and the research views, desktop and mobile, light and dark samples. */
import { expect, test } from '@playwright/test';
import { mkdirSync } from 'node:fs';
import path from 'node:path';

const OUT = path.resolve(process.cwd(), '..', 'final_review', 'ui');
mkdirSync(OUT, { recursive: true });

const SCREENS = [
  ['01-home', '/#/'],
  ['02-explore-fantasy', '/#/explore'],
  ['03-explore-sprint-baserunning', '/#/explore?group=performance&target=baserunning_rv&metric=sprint_speed'],
  ['04-explore-sprint-woba', '/#/explore?group=performance&target=hitting_woba&metric=sprint_speed'],
  ['05-explore-sprint-sb', '/#/explore?group=fantasy&target=sb&metric=sprint_speed'],
  ['06-explore-not-evaluated', '/#/explore?group=performance&target=pitching_fip&metric=sprint_speed'],
  ['07-fantasy-results-hr', '/#/fantasy-results?category=hr'],
  ['08-fantasy-results-sb', '/#/fantasy-results?category=sb'],
  ['09-fantasy-results-era', '/#/fantasy-results?category=era'],
  ['10-fantasy-results-whip', '/#/fantasy-results?category=whip'],
  ['11-player-stories', '/#/players'],
  ['12-player-stories-extremes', '/#/players?rule=best'],
  ['13-how-it-works', '/#/how-it-works'],
  ['14-how-fantasy-baseball-works', '/#/how-it-works/fantasy-baseball'],
  ['20-research-metric-evidence', '/#/research/metric?metric=sprint_speed&target=baserunning_rv'],
  ['21-research-fantasy-details', '/#/research/fantasy?target=hr'],
  ['22-research-models', '/#/research/models?target=pitching_fip'],
  ['23-research-all-cases', '/#/research/cases'],
  ['24-research-earlier-bridge', '/#/research/bridge'],
  ['25-technical-documentation', '/#/how-it-works/technical'],
] as const;

const PRIMARY = new Set([
  '01-home',
  '02-explore-fantasy',
  '03-explore-sprint-baserunning',
  '07-fantasy-results-hr',
  '11-player-stories',
  '13-how-it-works',
  '14-how-fantasy-baseball-works',
]);

for (const vp of [
  { tag: 'desktop-1440', width: 1440, height: 900 },
  { tag: 'mobile-390', width: 390, height: 844 },
]) {
  test(`screenshots ${vp.tag} (light)`, async ({ browser }) => {
    const context = await browser.newContext({ viewport: { width: vp.width, height: vp.height }, colorScheme: 'light' });
    const page = await context.newPage();
    for (const [name, url] of SCREENS) {
      await page.goto(url);
      await expect(page.locator('h1')).toBeVisible();
      await page.waitForLoadState('networkidle');
      await page.waitForTimeout(250);
      await page.screenshot({ path: path.join(OUT, `${name}-${vp.tag}.jpg`), fullPage: true, type: 'jpeg', quality: 60 });
    }
    // the first screen only, to show what a newcomer sees before scrolling
    await page.goto('/#/');
    await page.waitForLoadState('networkidle');
    await page.screenshot({ path: path.join(OUT, `00-home-first-screen-${vp.tag}.jpg`), type: 'jpeg', quality: 60 });
    await context.close();
  });

  test(`screenshots ${vp.tag} (dark samples)`, async ({ browser }) => {
    const context = await browser.newContext({ viewport: { width: vp.width, height: vp.height }, colorScheme: 'dark' });
    const page = await context.newPage();
    for (const [name, url] of SCREENS) {
      if (!PRIMARY.has(name)) continue;
      await page.goto(url);
      await expect(page.locator('h1')).toBeVisible();
      await page.waitForLoadState('networkidle');
      await page.waitForTimeout(250);
      await page.screenshot({ path: path.join(OUT, `${name}-${vp.tag}-dark.jpg`), fullPage: true, type: 'jpeg', quality: 60 });
    }
    await context.close();
  });
}

test('screenshots 768 and 1280 (primary destinations)', async ({ browser }) => {
  for (const width of [768, 1280]) {
    const context = await browser.newContext({ viewport: { width, height: 900 }, colorScheme: 'light' });
    const page = await context.newPage();
    for (const [name, url] of SCREENS) {
      if (!PRIMARY.has(name)) continue;
      await page.goto(url);
      await expect(page.locator('h1')).toBeVisible();
      await page.waitForLoadState('networkidle');
      await page.screenshot({ path: path.join(OUT, `${name}-${width}.jpg`), fullPage: true, type: 'jpeg', quality: 60 });
    }
    await context.close();
  }
});
