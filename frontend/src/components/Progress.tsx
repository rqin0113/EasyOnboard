export function ProgressBar({ done, total }: { done: number; total: number }) {
  const pct = total ? Math.round((100 * done) / total) : 0;
  return <div className="progress">
    <div className="progress-top"><b>{pct}%</b><span>{done} of {total} steps complete</span></div>
    <div className="bar" role="progressbar" aria-valuenow={pct} aria-valuemin={0} aria-valuemax={100}><div style={{ width: `${pct}%` }} /></div>
  </div>;
}
