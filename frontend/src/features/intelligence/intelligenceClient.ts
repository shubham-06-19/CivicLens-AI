export const domains = ['water','flood','heat','atmosphere','roads','nutrition','sanitation','education','development'] as const;
export type Domain = typeof domains[number];
export const domainLabels: Record<Domain,string> = {
  water:'Water', flood:'Flood', heat:'Heat', atmosphere:'Atmosphere', roads:'Roads',
  nutrition:'School meals', sanitation:'Sanitation', education:'School facilities', development:'Development'
};
export type Area = {id:string;name:string};
export type Source = {evidenceId:string;observationId?:string;artifactId?:string;sourceId?:string;observedAt?:string;license?:string;attribution?:string};
export type Citation = {findingId:string;jobId:string;areaId?:string;domain:string;status:string;coverage:number;algorithm:string;version:string;uncertainty?:unknown;sources:Source[]};
export type Claim = {text:string;findingId:string};
export type Answer = {id:string;areaId?:string;areaIds?:string[];question?:string;mode:string;answer:string;abstained:boolean;claims?:Claim[];citations:Citation[];limitations:string[]};
export type History = {id:string;question:string;createdAt:string};

export class IntelligenceError extends Error {
  constructor(public readonly kind:'auth'|'timeout'|'unavailable'|'invalid'|'request', message:string) { super(message); }
}

export async function intelligenceRequest<T>(path:string, token:string, body?:unknown):Promise<T> {
  const controller = new AbortController();
  const timer = window.setTimeout(()=>controller.abort(), 90000);
  try {
    const response=await fetch('/api/v1/intelligence'+path,{
      method:body===undefined?'GET':'POST', signal:controller.signal,
      headers:{Authorization:'Bearer '+token,...(body===undefined?{}:{'Content-Type':'application/json'})},
      ...(body===undefined?{}:{body:JSON.stringify(body)})
    });
    if(response.status===401||response.status===403||response.status===404)
      throw new IntelligenceError('auth','This information is unavailable for your account. Sign in again or choose an authorized area.');
    if(!response.ok) throw new IntelligenceError(response.status>=500?'unavailable':'request',
      response.status>=500?'The evidence service is unavailable. Try again later.':'The request could not be completed. Check your question and filters.');
    try { return await response.json() as T; }
    catch { throw new IntelligenceError('invalid','The service returned an unreadable response. Please try again.'); }
  } catch(error) {
    if(error instanceof IntelligenceError) throw error;
    if(controller.signal.aborted) throw new IntelligenceError('timeout','The request took too long. It may still appear in your history. Check before asking again.');
    throw new IntelligenceError('unavailable','The evidence service could not be reached. Check your connection and try again.');
  } finally { window.clearTimeout(timer); }
}

export function validAnswer(value:unknown): value is Answer {
  if(!value||typeof value!=='object') return false;
  const a=value as Partial<Answer>;
  return typeof a.id==='string' && typeof a.answer==='string' && typeof a.mode==='string' &&
    typeof a.abstained==='boolean' && Array.isArray(a.limitations) && a.limitations.every(l=>typeof l==='string') &&
    Array.isArray(a.citations) && a.citations.every(c=>c && typeof c.findingId==='string' &&
      typeof c.domain==='string' && typeof c.status==='string' && Number.isFinite(c.coverage) &&
      c.coverage>=0 && c.coverage<=1 && Array.isArray(c.sources) && c.sources.every(s=>s && typeof s.evidenceId==='string')) &&
    (a.claims===undefined || Array.isArray(a.claims) && a.claims.every(c=>c && typeof c.text==='string' &&
      a.citations!.some(s=>s.findingId===c.findingId)));
}
export function labelFor(domain:string) { return domainLabels[domain as Domain] || domain; }

export async function authorizedContent(path:string, token:string):Promise<Blob> {
  let response:Response;
  try { response=await fetch(path,{headers:{Authorization:'Bearer '+token},signal:AbortSignal.timeout(30000)}); }
  catch { throw new IntelligenceError('unavailable','The file could not be reached. Please try again.'); }
  if(response.status===401||response.status===403||response.status===404)
    throw new IntelligenceError('auth','This file is unavailable for your account.');
  if(!response.ok) throw new IntelligenceError('unavailable','The file could not be loaded. Please try again.');
  return response.blob();
}
export function saveFile(blob:Blob,name:string) {
  const url=URL.createObjectURL(blob);
  const link=document.createElement('a'); link.href=url; link.download=name; link.click();
  window.setTimeout(()=>URL.revokeObjectURL(url),1000);
}
