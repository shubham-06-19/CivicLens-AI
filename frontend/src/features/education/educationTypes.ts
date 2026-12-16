import type {CandidateAnalysis} from '../../components/visualSuggestionTypes';
export type Box = {x:number;y:number;width:number;height:number};
export const categories = ['CLASSROOM','BUILDING','SANITATION','DRINKING_WATER','ACCESSIBILITY'] as const;
export const defects = ['VISIBLE_DAMAGE','CRACK','LEAK_OR_DAMP','MISSING_OR_BROKEN_FIXTURE','OBSTRUCTION','VISIBLE_ACCESS_BARRIER','OTHER_VISIBLE_CONDITION'] as const;
export type Candidate = {type:string;box:Box};
export type Facility = {id:string;areaId:string;name:string;declaredConditions:string};
export type Photo = {id:string;category:string;viewpoint:string;capturedAt:string;sourceUrl:string|null;attribution:string;license:string;privacyState:string;sha256:string};
export type Review = {version:number;reviewer:string;disposition:string;candidates:Candidate[];declaredComparison:string;reason:string;createdAt:string};
export type Inspection = {jobId:string;photoId:string;state:string;category:string;viewpoint:string;capturedAt:string;
  result:null|{quality:{status:string;reasons:string[]};embedding_model:{id:string;revision:string;status:string};phash:string;detection_status:string;candidate_analysis?:CandidateAnalysis};reviews:Review[]};
export type Pair = {earlierPhotoId:string;laterPhotoId:string;category:string;viewpoint:string;earlierAt:string;laterAt:string};
export function normalizedBox(ax:number,ay:number,bx:number,by:number):Box|null {
  if (![ax,ay,bx,by].every(Number.isFinite)) return null;
  const clamp=(n:number)=>Math.max(0,Math.min(1,n));
  const x=Math.min(clamp(ax),clamp(bx)),y=Math.min(clamp(ay),clamp(by));
  const width=Math.abs(clamp(ax)-clamp(bx)),height=Math.abs(clamp(ay)-clamp(by));
  return width>0 && height>0?{x,y,width,height}:null;
}
