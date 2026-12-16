export type SuggestionBox = { x: number; y: number; width: number; height: number };
export type VisualCandidate = { type: string; label: string; score: number; box: SuggestionBox };
export type CandidateAnalysis = {
  status: 'REVIEW_REQUIRED' | 'ABSTAINED';
  reason: string | null;
  candidates: VisualCandidate[];
};
export const suggestionTypes = {
  roads: ['POTHOLE', 'CRACKING', 'SURFACE_DETERIORATION'],
  nutrition: ['RICE', 'ROTI', 'DAL', 'VEGETABLE_CURRY', 'IDLI', 'DOSA'],
  sanitation: ['WASTE_ACCUMULATION', 'OVERFLOWING_BIN'],
  education: ['VISIBLE_DAMAGE', 'CRACK', 'LEAK_OR_DAMP', 'MISSING_OR_BROKEN_FIXTURE', 'OBSTRUCTION', 'VISIBLE_ACCESS_BARRIER', 'OTHER_VISIBLE_CONDITION'],
} as const;
export type VisualDomain = keyof typeof suggestionTypes;

export function validSuggestions(analysis: CandidateAnalysis | null | undefined, domain: VisualDomain): VisualCandidate[] {
  if (analysis?.status !== 'REVIEW_REQUIRED' || !Array.isArray(analysis.candidates)) return [];
  return analysis.candidates.slice(0, 8).filter(c => {
    if (!c || !(suggestionTypes[domain] as readonly string[]).includes(c.type) ||
      typeof c.label !== 'string' || !Number.isFinite(c.score) || c.score < 0 || c.score > 1 || !c.box) return false;
    const { x, y, width, height } = c.box;
    return [x, y, width, height].every(Number.isFinite) && x >= 0 && y >= 0 &&
      width > 0 && height > 0 && x + width <= 1.000000001 && y + height <= 1.000000001;
  });
}
