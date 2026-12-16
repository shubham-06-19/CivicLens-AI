import type { ReactNode } from 'react';
import {validSuggestions, type CandidateAnalysis, type VisualDomain, type VisualCandidate} from './visualSuggestionTypes';

export function VisualSuggestions({ analysis, domain, onAdd, children }: {
  analysis?: CandidateAnalysis | null; domain: VisualDomain; onAdd: (candidate: VisualCandidate) => void; children?: ReactNode;
}) {
  const candidates = validSuggestions(analysis, domain);
  return <section aria-label="Automated visual suggestions">
    <h3>Automated visual suggestions</h3>
    {candidates.length ? <>
      <p>Unconfirmed suggestions. Scores are uncalibrated. Inspect the image before adding a candidate to your review.</p>
      <ul>{candidates.map((c, i) => <li key={i}>
        {c.label} · score {c.score.toFixed(3)}{' '}
        <button type="button" onClick={() => onAdd(c)}>Add to review draft</button>
      </li>)}</ul>
    </> : <p>Model abstained or suggestions are unavailable. Continue with manual review.</p>}
    {children}
  </section>;
}
