import type {CandidateAnalysis} from '../../components/visualSuggestionTypes';
const base=(import.meta.env.VITE_API_BASE_URL||'').replace(/\/$/,'')+'/api/v1/sanitation';
export type Area={id:string;name:string;geometry:GeoJSON.Polygon|GeoJSON.MultiPolygon};
export type Box={x:number;y:number;width:number;height:number};
export type Candidate={type:'WASTE_ACCUMULATION'|'OVERFLOWING_BIN';box:Box;confidence:number|null;priority:'LOW'|'MEDIUM'|'HIGH'|'UNASSESSED'};
export type Review={version:number;status:string;candidates:Candidate[];reason:string;reviewer:string;createdAt:string};
export type Observation={id:string;imageId:string;reportId:string|null;sourceId:string;capturedAt:string;longitude:number;latitude:number;
 details:{provider:string;attribution:string;license:string;source_url?:string;quality:{status:string;reasons:string[]};model:{id:string;status:string};detection_status:string;candidate_analysis?:CandidateAnalysis};duplicateAlerts:Array<{observationId:string;exact:boolean;phashDistance:number;cosineSimilarity:number|null}>;reviews:Review[]};
export type Run={runId:string;jobId:string;observations:Observation[]};
export type Finding={observationId:string;runId:string;capturedAt:string;longitude:number;latitude:number;candidates:Candidate[];reason:string;version:number};
export type History={runId:string;jobId:string;sourceMode:string;state:string;createdAt:string};
async function call<T>(path:string,token:string,init:RequestInit={}):Promise<T>{
 const r=await fetch(base+path,{...init,headers:{Authorization:'Bearer '+token,...init.headers}});
 if(r.status===409&&path.endsWith('/reviews'))throw new Error('This review changed. Reload the observation before saving.');
 if(!r.ok){const p=await r.json().catch(()=>({}));throw new Error(p.detail||p.title||'Request failed ('+r.status+')')}
 const body=await r.text();return body?JSON.parse(body) as T:undefined as T;
}
const json=(body:unknown):RequestInit=>({method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});
function metadata(value:unknown){let s='';for(const b of new TextEncoder().encode(JSON.stringify(value)))s+=String.fromCharCode(b);return btoa(s).replace(/\+/g,'-').replace(/\//g,'_').replace(/=+$/,'')}
export const api={
 findings:(id:string,t:string)=>call<Finding[]>('/areas/'+encodeURIComponent(id)+'/findings',t),
 areas:(t:string)=>call<Area[]>('/areas',t),
 runs:(id:string,t:string)=>call<History[]>('/runs?areaId='+encodeURIComponent(id),t),
 run:(id:string,t:string)=>call<Run>('/runs/'+encodeURIComponent(id),t),
 observation:(id:string,t:string)=>call<Observation>('/observations/'+encodeURIComponent(id),t),
 search:(v:unknown,t:string,key:string)=>{const init=json(v);init.headers={...init.headers,'Idempotency-Key':key};return call<{runId:string;jobId:string}>('/analyses',t,init)},
 upload:(v:unknown,file:File,t:string,key:string)=>call<{runId:string;jobId:string}>('/observations',t,{method:'POST',headers:{'Content-Type':'application/octet-stream','Idempotency-Key':key,'X-Sanitation-Metadata':metadata(v)},body:file}),
 review:(id:string,v:unknown,t:string)=>call('/observations/'+encodeURIComponent(id)+'/reviews',t,json(v)),
 compare:(a:string,b:string,t:string)=>call<{earlier:string;later:string;distanceMetres:number;status:string;limitation:string}>('/comparison?first='+encodeURIComponent(a)+'&second='+encodeURIComponent(b),t),
 grant:(id:string,subject:string,t:string)=>call('/areas/'+encodeURIComponent(id)+'/reviewers',t,json({subject})),
 image:async(id:string,imageId:string,t:string)=>{const r=await fetch(base+'/observations/'+encodeURIComponent(id)+'/artifacts/'+encodeURIComponent(imageId),{headers:{Authorization:'Bearer '+t}});if(!r.ok)throw new Error('Image access denied');return r.blob()}
};
