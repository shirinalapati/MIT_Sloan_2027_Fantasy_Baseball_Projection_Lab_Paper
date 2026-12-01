/**
 * Research view: the seven pre-specified single-metric contrasts (H1–H7) across three evaluation
 * designs. Moved from the old Home page to the technical documentation (data and wording unchanged).
 */
import type { Flagship, Meta, Target } from '../data/schemas';
import { ForestPlot, type ForestRow } from './charts/ForestPlot';
import { ResultMeta } from './ResultMeta';
import { SOURCE_FILES } from '../data/constants';
import { fmtCI, fmtP, fmtPct } from '../lib/format';
import { parseCi } from '../lib/simple';

const DESIGNS: Array<{ col: keyof Flagship; label: string; hollow?: boolean }> = [
  { col: '2019–25 pooled, % [cluster CI]', label: 'Pooled 2019–25 (7 folds)' },
  { col: 'Nested 2021–25, %', label: 'Nested 2021–25' },
  { col: '2026 holdout, %', label: '2026 check', hollow: true },
];

export function flagshipRows(flagships: Flagship[]): ForestRow[] {
  const rows: ForestRow[] = [];
  for (const f of flagships) {
    for (const d of DESIGNS) {
      const ci = parseCi(String(f[d.col]));
      if (!ci) continue;
      const label = d.col === '2026 holdout, %' ? `${d.label} (n = ${f['2026 n']})` : d.label;
      rows.push({
        key: `${f.Hypothesis}-${d.col}`,
        group: `${f.Hypothesis} · ${f.Contrast}`,
        label,
        labelText: `${f.Hypothesis} ${f.Contrast}, ${label}`,
        est: ci.est,
        lo: ci.lo,
        hi: ci.hi,
        hollow: d.hollow,
        valueText: fmtPct(ci.est),
        valueSub: fmtCI(ci.lo, ci.hi),
        // The p-values belong to the pooled contrast; the nested and 2026 rows (2026 is exploratory) carry none.
        tableExtra:
          d.col === '2019–25 pooled, % [cluster CI]'
            ? { holm: fmtP(f['Holm-adjusted p (H1–H6)']), bh: fmtP(f['BH q (all 208)']) }
            : { holm: '—', bh: '—' },
      });
    }
  }
  return rows;
}

export function FlagshipContrasts({ flagships, meta, targets }: { flagships: Flagship[]; meta: Meta; targets: Target[] }) {
  return (
    <div className="card">
      <ForestPlot
        title="ΔRMSE % from adding one metric, by design"
        subtitle={`Source: ${SOURCE_FILES.flagships} · ${meta.evidence_tiers.historical}`}
        rows={flagshipRows(flagships)}
        axisLabel="ΔRMSE, % of baseline RMSE"
        betterLabel="forecast more accurate"
        worseLabel="less accurate"
        unit="%"
        extraColumns={[
          { key: 'holm', label: 'Holm-adjusted p (H1–H6)', num: true },
          { key: 'bh', label: 'BH q (all 208)', num: true },
        ]}
        tableCaption="Headline contrasts: estimate and 95% CI by design"
      />
      <ResultMeta
        targetDefinition={`Each contrast uses its own target: ${targets.map((t) => t.label).join('; ')}.`}
        population="Each target's own eligibility rule in both seasons; 2026 n is shown per row."
        seasons="Pooled 2019–25 (7 expanding folds, outcomes 2019–2025); nested outer years 2021–25; 2026 frozen-in-workflow check."
        method="Ridge regression: history baseline versus baseline + one metric, scored out of time on identical rows."
        ciType={meta.ci_definition}
        tier={{ key: 'historical', label: `${meta.evidence_tiers.historical} (2026 rows: ${meta.evidence_tiers['historical-2026']})` }}
        sources={[SOURCE_FILES.flagships]}
        sha256={meta.sources_sha256}
        extra={[
          ['Multiplicity', 'Holm-adjusted p within H1–H6 and BH q across all 208 evaluations are in the data table (pooled rows only).'],
          [
            'Estimands',
            'The pooled 2019–25 row is one bootstrap estimate on the pooled out-of-time errors. The Metric Explorer reports the mean of the seven fold-level changes instead, so its point estimate can differ slightly.',
          ],
        ]}
      />
    </div>
  );
}
