import type {CandidateAnalysis} from '../../components/visualSuggestionTypes';
export type DefectType='POTHOLE'|'CRACKING'|'SURFACE_DETERIORATION';
export type ReviewStatus='CANDIDATE'|'NO_VISIBLE_DEFECT'|'UNCERTAIN'|'NOT_ROAD_SCENE';
export type Box={x:number;y:number;width:number;height:number};
export type Candidate={type:DefectType;box:Box;confidence:number|null};
export type RoadObservation={findingId:string;artifactId:string;observation:{image_id:string;captured_at:string;longitude:number;latitude:number;source_url:string;attribution:string;license_url:string;contributor_profile_url?:string|null;quality:{status:string;reasons:string[]};detection_status:string;candidate_analysis?:CandidateAnalysis};review:{status:ReviewStatus;candidates:Candidate[];version:number;reviewedAt?:string;reviewedBy?:string}|null};
export type ComparisonPair={image_ids:[string,string];distance_m:number;heading_difference_degrees:number;days_apart:number;status:string};
export type RoadAnalysis={jobId:string;state:string;summary:{summary:{image_count:number;usable_for_review:number;low_quality:number;near_duplicate_candidates:unknown[];exact_duplicate_pairs:unknown[];historical_comparison_candidates:ComparisonPair[];historical_comparison_status:string};limitations:string[]}|null;observations:RoadObservation[]};
export function normalizedBox(x1:number,y1:number,x2:number,y2:number):Box|null {
  if (![x1,y1,x2,y2].every(Number.isFinite))return null;
  const x=Math.max(0,Math.min(1,Math.min(x1,x2))),y=Math.max(0,Math.min(1,Math.min(y1,y2)));
  const right=Math.max(0,Math.min(1,Math.max(x1,x2))),bottom=Math.max(0,Math.min(1,Math.max(y1,y2)));
  return right>x&&bottom>y?{x,y,width:right-x,height:bottom-y}:null;
}
