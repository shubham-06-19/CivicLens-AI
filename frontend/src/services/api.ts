import type { AnalysisRequest, Area, Domain, Evidence, Finding, Job, JobAccepted, Problem } from '../types/api';
const base=(import.meta.env.VITE_API_BASE_URL||'').replace(/\/$/,'');
async function request<T>(path:string, init:RequestInit={}, token?:string):Promise<T>{
 const response=await fetch(`${base}/api/v1${path}`,{...init,headers:{'Content-Type':'application/json',...(token?{Authorization:`Bearer ${token}`} :{}),...init.headers}});
 if(!response.ok){let problem:Problem;try{problem=await response.json()}catch{problem={type:'about:blank',title:response.statusText,status:response.status,code:'HTTP_ERROR',correlationId:response.headers.get('X-Correlation-ID')||'unknown',retryable:response.status>=500}};throw Object.assign(new Error(problem.detail||problem.title),{problem})}if(response.status===204||response.status===205)return undefined as T;
 return response.json() as Promise<T>
}
export const api={createArea:(body:{name:string;geometry:GeoJSON.Polygon|GeoJSON.MultiPolygon},token:string)=>request<Area>('/areas',{method:'POST',body:JSON.stringify(body)},token),submit:(domain:Domain,body:AnalysisRequest,token:string,key:string=crypto.randomUUID())=>request<JobAccepted>(`/${domain}/analyses`,{method:'POST',headers:{'Idempotency-Key':key},body:JSON.stringify(body)},token),diagnostic:(body:AnalysisRequest,token:string,key:string=crypto.randomUUID())=>request<JobAccepted>('/diagnostics/analyses',{method:'POST',headers:{'Idempotency-Key':key},body:JSON.stringify(body)},token),job:(id:string,token:string)=>request<Job>(`/jobs/${encodeURIComponent(id)}`,{},token),cancel:(id:string,token:string)=>request<void>(`/jobs/${encodeURIComponent(id)}/cancellation`,{method:'POST'},token),finding:(id:string,token:string)=>request<Finding>(`/findings/${encodeURIComponent(id)}`,{},token),areaFindings:(id:string,token:string)=>request<GeoJSON.FeatureCollection>(`/areas/${encodeURIComponent(id)}/findings?limit=100`,{},token),evidence:(id:string,token:string)=>request<Evidence>(`/evidence/${encodeURIComponent(id)}`,{},token)};

export interface WaterAnalysis {
 jobId:string; state:string; startDate:string; endDate:string; threshold:number; maxCloudCover:number;
 summary?:Record<string,unknown>|null; comparison?:Record<string,unknown>|null;
 artifacts:Array<{id:string;name:string;mediaType:string}>;
}
export interface WaterAccepted {jobId:string;state:string;statusUrl:string;correlationId:string}
export const waterApi={
 areas:(token:string)=>request<Area[]>('/water/areas',{},token),
 submit:(body:{areaId:string;startDate:string;endDate:string;threshold:number;maxCloudCover:number},token:string,key:string=crypto.randomUUID())=>request<WaterAccepted>('/water/analysis-requests',{method:'POST',headers:{'Idempotency-Key':key},body:JSON.stringify(body)},token),
 analysis:(id:string,token:string)=>request<WaterAnalysis>(`/water/analysis-requests/${encodeURIComponent(id)}`,{},token),
 artifact:async(id:string,token:string):Promise<Blob>=>{const response=await fetch(`${base}/api/v1/artifacts/${encodeURIComponent(id)}/content`,{headers:{Authorization:`Bearer ${token}`}});if(!response.ok)throw new Error(`Artifact request failed (${response.status})`);return response.blob()}
};
