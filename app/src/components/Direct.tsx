/** Small building blocks for Question 2 (direct fantasy targets) results. Text + icon, never color alone. */
import type { ReactNode } from 'react';
import { directVerdictInfo, intervalReading, type ResolvedTier, type SourceRef, type VerdictInfo } from '../lib/direct';
import { FantasyIcon, FlaskIcon } from './Icons';

function ToneBadge({ info, size, data }: { info: VerdictInfo; size?: 'sm'; data?: string }) {
  return (
    <span className={`badge f-${info.tone}${size === 'sm' ? ' sm' : ''} badge-wrap`} data-verdict={data ?? info.label}>
      <FantasyIcon tone={info.tone} size={size === 'sm' ? 12 : 14} />
      <span>{info.label}</span>
    </span>
  );
}

/** Registered verdict of a primary or secondary comparison ("adds information (player level)", …). */
export function DirectVerdictBadge({ verdict, size }: { verdict: string; size?: 'sm' }) {
  return <ToneBadge info={directVerdictInfo(verdict)} size={size} data={verdict || 'none'} />;
}

/** For rows that carry no test (2026, descriptive): where the interval sits relative to zero. */
export function IntervalBadge({ lo, hi, size }: { lo: number; hi: number; size?: 'sm' }) {
  return <ToneBadge info={intervalReading(lo, hi)} size={size} />;
}

/** Visible label for exploratory content. */
export function ExploratoryTag({ children = 'Exploratory: no p-values' }: { children?: ReactNode }) {
  return <span className="tag-exploratory">{children}</span>;
}

/** "†" marker for a history-derivative metric, with its meaning for screen readers. */
export function HdMark() {
  return (
    <>
      <span className="hd-mark" aria-hidden="true" title="History-derivative">
        †
      </span>
      <span className="sr-only"> (history-derivative)</span>
    </>
  );
}

export function HdLegend() {
  return (
    <span className="hd-legend">
      <span aria-hidden="true">†</span> History-derivative: re-expresses the category&apos;s own history (for example ISO or wOBA contain
      home runs). Evaluated, but reported separately and never counted as a new process discovery.
    </span>
  );
}

/** One-line evidence tier and provenance (source path + short sha256) for a result card. */
export function ProvenanceLine({ tier, sources, illustrative }: { tier: ResolvedTier; sources: SourceRef[]; illustrative?: boolean }) {
  return (
    <div className="provenance">
      <span className={`tier-tag${illustrative ? ' illustrative' : ''}`}>
        {illustrative ? <FlaskIcon size={13} /> : null}
        <span>
          Evidence {tier.number ? `tier ${tier.number}` : 'tier'}: {tier.text}
        </span>
      </span>
      <span className="provenance-src">
        Source{sources.length > 1 ? 's' : ''}:{' '}
        {sources.map((s, i) => (
          <span key={s.key}>
            {i ? '; ' : ''}
            <code>{s.path}</code> · sha256 <span className="hash">{s.sha256.slice(0, 12)}…</span>
          </span>
        ))}
      </span>
    </div>
  );
}
