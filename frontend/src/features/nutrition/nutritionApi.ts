import type {CandidateAnalysis} from '../../components/visualSuggestionTypes';
const base=(import.meta.env.VITE_API_BASE_URL||'').replace(/\/$/,'')+'/api/v1/nutrition';
export type Institution={id:string;areaId:string;name:string};
export type Review={reviewer:string;disposition:string;visibleItems:string[];comparison:{matched:string[];notObserved:string[];status:string};reason:string;createdAt:string};
export type Observation={id:string;jobId:string;state:string;serviceDate:string;menuVersion:number;declaredMenu:string[];analysis:null|{quality:{status:string;reasons:string[]};recognition_status:string;candidate_analysis?:CandidateAnalysis;embedding_model:{id:string;revision:string;status:string};embedding_seconds:number};duplicateAlerts:Array<{observationId:string;exact:boolean;phashDistance:number;cosineSimilarity:number|null}>;imageId:string;attribution:string;authorizationBasis:string;reviews:Review[];artifacts:Array<{id:string;name:string;mediaType:string}>};
export type Similar={observationId:string;phashDistance:number|null;cosineSimilarity:number|null};
async function call<T>(path:string,token:string,init:RequestInit={}):Promise<T>{
 const response=await fetch(base+path,{...init,headers:{Authorization:'Bearer '+token,...init.headers}});
 if(!response.ok){const p=await response.json().catch(()=>({}));throw new Error(p.detail||p.title||'Request failed ('+response.status+')')}
 if(response.status===204||response.headers.get('content-length')==='0')return undefined as T;
 const body=await response.text();return body?JSON.parse(body) as T:undefined as T;
}
function encodeMetadata(value:unknown):string{
 const bytes=new TextEncoder().encode(JSON.stringify(value));let binary='';for(const b of bytes)binary+=String.fromCharCode(b);
 return btoa(binary).replace(/\+/g,'-').replace(/\//g,'_').replace(/=+$/,'');
}
export const nutritionApi={
 institutions:(token:string)=>call<Institution[]>('/institutions',token),
 createInstitution:(areaId:string,name:string,token:string)=>call<Institution>('/institutions',token,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({areaId,name})}),
 grant:(id:string,subject:string,token:string)=>call<void>('/institutions/'+encodeURIComponent(id)+'/reviewers',token,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({subject})}),
 observation:(id:string,token:string)=>call<Observation>('/observations/'+encodeURIComponent(id),token),
 observations:(id:string,token:string)=>call<Observation[]>('/observations?institutionId='+encodeURIComponent(id),token),
 submit:(metadata:unknown,file:File,token:string,key:string)=>call<{id:string;jobId:string;state:string}>('/observations',token,{method:'POST',headers:{'Content-Type':'application/octet-stream','Idempotency-Key':key,'X-Nutrition-Metadata':encodeMetadata(metadata)},body:file}),
 review:(id:string,body:unknown,token:string)=>call<{id:string}>('/observations/'+encodeURIComponent(id)+'/reviews',token,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}),
 similar:(id:string,token:string)=>call<Similar[]>('/observations/'+encodeURIComponent(id)+'/similar',token),
 artifact:async(id:string,artifactId:string,token:string)=>{const r=await fetch(base+'/observations/'+encodeURIComponent(id)+'/artifacts/'+encodeURIComponent(artifactId),{headers:{Authorization:'Bearer '+token}});if(!r.ok)throw new Error('Evidence unavailable ('+r.status+')');return r.blob()}
};
