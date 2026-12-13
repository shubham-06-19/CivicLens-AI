import type { AnalysisRequest, Domain, Finding, Job, JobAccepted, Problem } from '../types/api';
const base=(import.meta.env.VITE_API_BASE_URL||'').replace(/\/$/,'');
async function request<T>(path:string, init:RequestInit={}, token?:string):Promise<T>{
 const response=await fetch(`${base}/api/v1${path}`,{...init,headers:{'Content-Type':'application/json',...(token?{Authorization:`Bearer ${token}`} :{}),...init.headers}});
 if(!response.ok){let problem:Problem;try{problem=await response.json()}catch{problem={type:'about:blank',title:response.statusText,status:response.status,code:'HTTP_ERROR',correlationId:response.headers.get('X-Correlation-ID')||'unknown',retryable:response.status>=500}};throw Object.assign(new Error(problem.detail||problem.title),{problem})}
 return response.json() as Promise<T>
}
export const api={submit:(domain:Domain,body:AnalysisRequest,token:string,key:string=crypto.randomUUID())=>request<JobAccepted>(`/${domain}/analyses`,{method:'POST',headers:{'Idempotency-Key':key},body:JSON.stringify(body)},token),job:(id:string,token:string)=>request<Job>(`/jobs/${encodeURIComponent(id)}`,{},token),finding:(id:string,token:string)=>request<Finding>(`/findings/${encodeURIComponent(id)}`,{},token)};
