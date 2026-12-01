/**
 * Building blocks for the plain-language pages: disclosures, a zero-based forecast-error chart,
 * a forecast-marker chart for player cases, plain badges, and a compact source list.
 * Meaning is always carried by words and shapes as well as color.
 */
import { useId, type ReactNode } from 'react';
import { DataTable, type TableColumn } from './charts/ChartFigure';
import { useMeasure } from './charts/useMeasure';
import { niceTicks, tickDigits } from './charts/scale';
import { fmt } from '../lib/format';
import type { SourceRef } from '../lib/direct';

// ---------------------------------------------------------------- disclosure
/** Native <details>: works with mouse, touch, keyboard and screen readers without script. */
export function Disclosure({
  summary,
  children,
  open,
  className,
  id,
}: {
  summary: ReactNode;
  children: ReactNode;
  open?: boolean;
  className?: string;
  id?: string;
}) {
  return (
    <details className={`disclosure${className ? ` ${className}` : ''}`} open={open} id={id}>
      <summary>{summary}</summary>
      <div className="disclosure-body">{children}</div>
    </details>
  );
}

// ---------------------------------------------------------------- badges
export type PlainTone = 'gain' | 'null' | 'harm' | 'context' | 'info';

function ToneIcon({ tone }: { tone: PlainTone }) {
  const common = { width: 16, height: 16, viewBox: '0 0 16 16', 'aria-hidden': true, focusable: false } as const;
  switch (tone) {
    case 'gain':
      return (
        <svg {...common}>
          <circle cx="8" cy="8" r="7" fill="var(--better)" />
          <path d="M4.6 8.3l2.2 2.2 4.6-4.8" fill="none" stroke="#fff" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      );
    case 'harm':
      return (
        <svg {...common}>
          <circle cx="8" cy="8" r="7" fill="var(--worse)" />
          <path d="M8 11.8v-7M5 7.6L8 4.6l3 3" fill="none" stroke="#fff" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      );
    case 'context':
      return (
        <svg {...common}>
          <rect x="2" y="2" width="12" height="12" rx="3" fill="none" stroke="currentColor" strokeWidth="1.5" />
          <path d="M5 8h6" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" />
        </svg>
      );
    case 'info':
      return (
        <svg {...common}>
          <circle cx="8" cy="8" r="6.4" fill="none" stroke="currentColor" strokeWidth="1.4" />
          <path d="M8 7.2v4" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" />
          <circle cx="8" cy="4.9" r="0.95" fill="currentColor" />
        </svg>
      );
    default:
      return (
        <svg {...common}>
          <circle cx="8" cy="8" r="6.3" fill="none" stroke="currentColor" strokeWidth="1.6" />
          <path d="M5 6.7h6M5 9.3h6" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" />
        </svg>
      );
  }
}

/** Text + icon badge. "Inconclusive" and "no reliable difference" use the neutral tone, never red. */
export function PlainBadge({ tone, children }: { tone: PlainTone; children: ReactNode }) {
  return (
    <span className={`plain-badge tone-${tone}`}>
      <ToneIcon tone={tone} />
      <span>{children}</span>
    </span>
  );
}

// ---------------------------------------------------------------- forecast-error chart
export interface ErrorBar {
  key: string;
  label: string;
  sub?: string;
  value: number;
  valueText: string;
  emphasis?: boolean;
}

/**
 * Forecast error (RMSE) of several models as horizontal bars on a zero-based axis.
 * A zero baseline keeps small differences small: no truncated axis can exaggerate a 0.6% gain.
 */
export function ErrorBars({
  title,
  subtitle,
  bars,
  unit,
  note,
}: {
  title: string;
  subtitle?: ReactNode;
  bars: ErrorBar[];
  unit: string;
  note?: ReactNode;
}) {
  const { ref, width } = useMeasure<HTMLDivElement>(320);
  const id = useId();
  const max = Math.max(...bars.map((b) => b.value)) * 1.08 || 1;
  const columns: TableColumn<ErrorBar>[] = [
    { key: 'model', label: 'Forecast', render: (b) => b.label },
    { key: 'value', label: `Typical prediction error (RMSE), ${unit}`, num: true, render: (b) => b.valueText },
  ];
  return (
    <figure className="error-bars" aria-labelledby={`eb-${id}`}>
      <figcaption>
        <span id={`eb-${id}`} className="chart-title">
          {title}
        </span>
        {subtitle ? <span className="chart-sub">{subtitle}</span> : null}
      </figcaption>
      <div ref={ref} className="eb-rows">
        {bars.map((b) => {
          const w = Math.max(2, (b.value / max) * Math.max(80, width - 8));
          return (
            <div className={`eb-row${b.emphasis ? ' emphasis' : ''}`} key={b.key}>
              <div className="eb-label">
                <span className="eb-name">{b.label}</span>
                {b.sub ? <span className="eb-sub">{b.sub}</span> : null}
              </div>
              <div className="eb-track" aria-hidden="true">
                <svg width="100%" height="22" focusable="false">
                  <rect x="0" y="3" width={w} height="16" rx="3" className={b.emphasis ? 'eb-bar emphasis' : 'eb-bar'} />
                </svg>
              </div>
              <div className="eb-value">{b.valueText}</div>
            </div>
          );
        })}
      </div>
      <p className="eb-axis-note">Bars start at zero; shorter is more accurate.</p>
      {note ? <p className="eb-note">{note}</p> : null}
      <details className="data-table">
        <summary>Show as a table</summary>
        <DataTable caption={title} columns={columns} rows={bars} rowKey={(b) => b.key} />
      </details>
    </figure>
  );
}

// ---------------------------------------------------------------- forecast markers (player cases)
export interface MarkerSpec {
  before: number;
  after: number;
  actual: number;
  digits: number;
  unit: string;
}

/**
 * One player-season on a shared native-stat axis: "Without the added stats" (circle), "With the added stats"
 * (diamond) and "Actual" (bar). The two error spans are drawn under the axis.
 */
export function ForecastMarkers({ spec, label }: { spec: MarkerSpec; label: string }) {
  const { ref, width } = useMeasure<HTMLDivElement>(300);
  const vals = [spec.before, spec.after, spec.actual];
  const vmin = Math.min(...vals);
  const vmax = Math.max(...vals);
  const span = vmax - vmin || Math.abs(vmax) || 1;
  const ticks = niceTicks(vmin - span * 0.15, vmax + span * 0.15, width < 360 ? 3 : 5);
  const lo = Math.min(ticks[0] ?? vmin, vmin - span * 0.1);
  const hi = Math.max(ticks[ticks.length - 1] ?? vmax, vmax + span * 0.1);
  const pad = 16;
  const inner = Math.max(60, width - pad * 2);
  const x = (v: number) => pad + ((v - lo) / (hi - lo || 1)) * inner;
  const f = (v: number) => fmt(v, spec.digits); // true minus sign, never "−0.0"
  const tdig = tickDigits(ticks);
  const rows = [
    { key: 'before', name: 'Without the added stats', v: spec.before },
    { key: 'after', name: 'With the added stats', v: spec.after },
    { key: 'actual', name: 'What actually happened', v: spec.actual },
  ];
  const AXIS_Y = 46;
  return (
    <figure className="markers">
      <div ref={ref} className="markers-plot">
        <svg
          width="100%"
          height="104"
          role="img"
          aria-label={`${label}: forecast without the added stats ${f(spec.before)}, with the added stats ${f(spec.after)}, what actually happened ${f(spec.actual)} ${spec.unit}.`}
        >
          <line x1={pad} x2={pad + inner} y1={AXIS_Y} y2={AXIS_Y} className="mk-axis" />
          {ticks
            .filter((t) => t >= lo - 1e-9 && t <= hi + 1e-9)
            .map((t) => (
              <g key={t}>
                <line x1={x(t)} x2={x(t)} y1={AXIS_Y - 4} y2={AXIS_Y + 4} className="mk-tick" />
                <text x={x(t)} y={AXIS_Y + 20} textAnchor="middle" className="mk-tick-label">
                  {fmt(t, tdig)}
                </text>
              </g>
            ))}
          {/* error spans: before (dashed) and after (solid), each from the forecast to the actual value */}
          <line x1={x(spec.before)} x2={x(spec.actual)} y1={AXIS_Y + 34} y2={AXIS_Y + 34} className="mk-span before" />
          <line x1={x(spec.after)} x2={x(spec.actual)} y1={AXIS_Y + 46} y2={AXIS_Y + 46} className="mk-span after" />
          <rect x={x(spec.actual) - 2} y={AXIS_Y - 24} width="4" height="30" className="mk-actual" />
          <circle cx={x(spec.before)} cy={AXIS_Y} r="7" className="mk-before" />
          <path d={`M${x(spec.after)},${AXIS_Y - 9} l9,9 l-9,9 l-9,-9 z`} className="mk-after" />
        </svg>
      </div>
      <figcaption className="sr-only">{label}</figcaption>
      <ul className="mk-legend">
        <li>
          <svg width="16" height="16" aria-hidden="true" focusable="false">
            <circle cx="8" cy="8" r="6" className="mk-before" />
          </svg>
          Without the added stats: <strong>{f(spec.before)}</strong>
          <span className="mk-key-line before" aria-hidden="true" /> <span className="muted">error {f(Math.abs(spec.before - spec.actual))}</span>
        </li>
        <li>
          <svg width="16" height="16" aria-hidden="true" focusable="false">
            <path d="M8,1 l7,7 l-7,7 l-7,-7 z" className="mk-after" />
          </svg>
          With the added stats: <strong>{f(spec.after)}</strong>
          <span className="mk-key-line after" aria-hidden="true" /> <span className="muted">error {f(Math.abs(spec.after - spec.actual))}</span>
        </li>
        <li>
          <svg width="16" height="16" aria-hidden="true" focusable="false">
            <rect x="6" y="1" width="4" height="14" className="mk-actual" />
          </svg>
          What actually happened: <strong>{f(spec.actual)}</strong>
        </li>
      </ul>
      <details className="data-table">
        <summary>Show as a table</summary>
        <DataTable
          caption={label}
          columns={[
            { key: 'name', label: 'Value', render: (r: (typeof rows)[number]) => r.name },
            { key: 'v', label: spec.unit, num: true, render: (r: (typeof rows)[number]) => f(r.v) },
          ]}
          rows={rows}
          rowKey={(r) => r.key}
        />
      </details>
    </figure>
  );
}

// ---------------------------------------------------------------- window strip (Question 2 screening)
export interface WindowCell {
  year: number;
  admitted: boolean;
  change: string;
  exploratory?: boolean;
}

/** One cell per yearly admission window: admitted or not (icon + word), and the screening change in error. */
export function WindowStrip({ cells, label }: { cells: WindowCell[]; label: string }) {
  return (
    <figure className="window-strip">
      <figcaption className="chart-title">{label}</figcaption>
      <ol className="ws-cells">
        {cells.map((c) => (
          <li key={c.year} className={`ws-cell${c.admitted ? ' admitted' : ''}${c.exploratory ? ' exploratory' : ''}`}>
            <span className="ws-year">
              {c.year}
              {c.exploratory ? '*' : ''}
            </span>
            <span className="ws-state">
              {c.admitted ? (
                <svg width="14" height="14" viewBox="0 0 16 16" aria-hidden="true" focusable="false">
                  <circle cx="8" cy="8" r="7" fill="var(--better)" />
                  <path d="M4.6 8.3l2.2 2.2 4.6-4.8" fill="none" stroke="#fff" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
                </svg>
              ) : (
                <svg width="14" height="14" viewBox="0 0 16 16" aria-hidden="true" focusable="false">
                  <circle cx="8" cy="8" r="6.3" fill="none" stroke="currentColor" strokeWidth="1.6" />
                  <path d="M5 8h6" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" />
                </svg>
              )}
              {c.admitted ? 'Kept' : 'Not kept'}
            </span>
            <span className="ws-change">{c.change}</span>
          </li>
        ))}
      </ol>
    </figure>
  );
}

// ---------------------------------------------------------------- sources
/** Compact provenance for the researcher layer: path + short checksum. */
export function SourceList({ sources }: { sources: SourceRef[] }) {
  if (!sources.length) return null;
  return (
    <ul className="source-list">
      {sources.map((s) => (
        <li key={s.key}>
          <code>{s.path}</code> <span className="muted">· sha256 {s.sha256.slice(0, 12)}…</span>
        </li>
      ))}
    </ul>
  );
}

/** Definition list used in the one-click detail layer. */
export function Facts({ items }: { items: Array<[string, ReactNode]> }) {
  return (
    <dl className="facts">
      {items.map(([k, v]) => (
        <div className="fact" key={k}>
          <dt>{k}</dt>
          <dd>{v}</dd>
        </div>
      ))}
    </dl>
  );
}
