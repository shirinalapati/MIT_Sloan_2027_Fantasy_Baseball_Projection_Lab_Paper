/**
 * The study's fantasy scope in one sentence, shared by every page that talks about fantasy categories so the
 * wording never drifts: four of the ten standard 5×5 categories, not every category or league format.
 */
import type { ReactNode } from 'react';
import { hrefFor } from '../router';
import { ROUTES } from '../lib/routes';

export const COVERAGE_SENTENCE =
  'I tested four of the ten standard 5×5 fantasy categories (home runs, stolen bases, ERA and WHIP), not every category or league format.';

export function CoverageNote({
  children,
  className = 'small muted',
  showLink = true,
}: {
  children?: ReactNode;
  className?: string;
  showLink?: boolean;
}) {
  return (
    <p className={`coverage-note ${className}`}>
      {COVERAGE_SENTENCE}
      {children ? <> {children}</> : null}
      {showLink ? (
        <>
          {' '}
          <a href={hrefFor(ROUTES.fantasyBasics)}>How fantasy baseball works</a>
        </>
      ) : null}
    </p>
  );
}
