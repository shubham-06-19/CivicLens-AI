type Group = {label: string; value: unknown};

function format(value: unknown): string {
  if (value === null || value === undefined) return 'Unavailable';
  if (typeof value === 'number') return Number.isFinite(value) ? value.toLocaleString('en-IN', {maximumFractionDigits: 6}) : 'Unavailable';
  if (typeof value === 'string') return value.replaceAll('_', ' ');
  if (typeof value === 'boolean') return value ? 'Yes' : 'No';
  return 'See details';
}

export function ReliabilityDetails({groups}: {groups: Group[]}) {
  const available = groups.filter(g => g.value !== null && typeof g.value === 'object' && !Array.isArray(g.value));
  if (!available.length) return null;
  return <details className="panel"><summary>Coverage and reliability diagnostics</summary>
    <p>These diagnostics describe observation support and uncertainty. Independent accuracy is unverified.</p>
    {available.map(({label, value}) => <section key={label}><h3>{label}</h3>
      <dl>{Object.entries(value as Record<string, unknown>).filter(([,v]) => v === null || typeof v !== 'object')
        .map(([key, v]) => <div key={key}><dt>{key.replaceAll('_', ' ')}</dt><dd>{format(v)}</dd></div>)}</dl>
      {Object.entries(value as Record<string, unknown>).some(([,v]) => v !== null && typeof v === 'object') &&
        <details><summary>Detailed measurements</summary><pre>{JSON.stringify(value, null, 2)}</pre></details>}
    </section>)}
  </details>;
}
