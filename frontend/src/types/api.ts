export type Domain = 'water'|'flood'|'heat'|'atmosphere'|'nutrition'|'roads'|'intelligence'|'sanitation'|'education'|'development';
export type JobState = 'QUEUED'|'RUNNING'|'RETRY_WAIT'|'SUCCEEDED'|'FAILED'|'CANCEL_REQUESTED'|'CANCELLED';
export interface Problem { type:string; title:string; status:number; detail?:string; code:string; correlationId:string; retryable:boolean }
export interface Job { jobId:string; state:JobState; progress:number; attempt:number; createdAt:string; error?:Problem|null; resultUrl?:string }
export interface JobAccepted { jobId:string; state:'QUEUED'; statusUrl:string; correlationId:string }
export interface Provenance { source:string; observedAt:string; license?:string; attribution?:string; algorithm?:string; version?:string; evidenceId?:string }
export interface Finding { id:string; jobId?:string; domain:Domain; status:'exploratory'|'validated'|'rejected'; coverage:number; provenance:Provenance[]; uncertainty?:Record<string,unknown>; geometry?:GeoJSON.Geometry; values?:Record<string,unknown> }
export interface AnalysisRequest { areaId:string; sourceObservationIds?:string[]; parameters?:Record<string,unknown>; parameterVersion:string }
export interface Area {id:string;name:string;geometry:GeoJSON.Polygon|GeoJSON.MultiPolygon}
export interface Evidence {id:string;kind:string;sourceObservationId?:string;artifactId?:string;sha256?:string;observedAt?:string;license?:string;attribution?:string}
