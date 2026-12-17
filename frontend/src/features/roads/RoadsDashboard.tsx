import {readable} from './reviewLabels';
import {SuggestionPanel,BoxFields} from './ReviewTools';
import {useEffect,useRef,useState,type PointerEvent as ReactPointerEvent} from 'react';
import {AoiSelector} from '../../components/AoiSelector';
import {auth} from '../../services/auth';
import type {Area,Job} from '../../types/api';
import {RoadMap} from './RoadMap';
import {RoadComparison} from './RoadComparison';
import {normalizedBox,type Box,type Candidate,type DefectType,type ReviewStatus,type RoadAnalysis,type RoadObservation} from './roadTypes';
import './roads.css';

const base=(import.meta.env.VITE_API_BASE_URL||'').replace(/\/$/,'');
async function request<T>(path:string,token:string,init:RequestInit={}):Promise<T>{
 const r=await fetch(base+'/api/v1/roads'+path,{...init,headers:{'Content-Type':'application/json',Authorization:'Bearer '+token,...init.headers}});
 if(r.status===409&&path.endsWith('/review'))throw new Error('This review changed. Reopen the analysis to load the latest version before saving.');
 if(!r.ok){const p=await r.json().catch(()=>({}));throw new Error(p.detail||p.title||`Roads request failed (${r.status})`)}return r.json() as Promise<T>;
}
async function jobStatus(id:string,token:string):Promise<Job>{const r=await fetch(base+'/api/v1/jobs/'+encodeURIComponent(id),{headers:{Authorization:'Bearer '+token}});if(!r.ok)throw new Error('Job status unavailable');return r.json() as Promise<Job>}

function ReviewImage({item,token,box,setBox}:{item:RoadObservation;token:string;box:Box|null;setBox:(box:Box|null)=>void}){
 const [url,setUrl]=useState(''),[error,setError]=useState('');const start=useRef<[number,number]|null>(null);
 useEffect(()=>{let active=true,objectUrl='';setUrl('');setError('');
  void fetch(`${base}/api/v1/artifacts/${encodeURIComponent(item.artifactId)}/content`,{headers:{Authorization:'Bearer '+token}})
   .then(r=>{if(!r.ok)throw new Error('Image access failed');return r.blob()}).then(blob=>{objectUrl=URL.createObjectURL(blob);if(active)setUrl(objectUrl);else URL.revokeObjectURL(objectUrl)})
   .catch(e=>{if(active)setError(e.message)});return()=>{active=false;if(objectUrl)URL.revokeObjectURL(objectUrl)};
 },[item.artifactId,token]);
 const position=(e:ReactPointerEvent<HTMLDivElement>):[number,number]=>{const r=e.currentTarget.getBoundingClientRect();return [(e.clientX-r.left)/r.width,(e.clientY-r.top)/r.height]};
 return <>{error&&<p role="alert">{error}</p>}{url&&<div className="roads-image" onPointerDown={e=>{start.current=position(e);e.currentTarget.setPointerCapture(e.pointerId)}}
  onPointerMove={e=>{if(start.current){const p=position(e);setBox(normalizedBox(...start.current,...p))}}}
  onPointerUp={e=>{if(start.current){const p=position(e);setBox(normalizedBox(...start.current,...p));start.current=null}}}
  onPointerCancel={()=>{start.current=null}}>
  <img src={url} alt={'Mapillary image '+item.observation.image_id} draggable={false}/>
  {box&&<span className="roads-box" style={{left:`${box.x*100}%`,top:`${box.y*100}%`,width:`${box.width*100}%`,height:`${box.height*100}%`}}/>}
 </div>}</>;
}

export function RoadsDashboard(){
 const [token,setToken]=useState(''),[area,setArea]=useState<Area>(),[drawing,setDrawing]=useState(false),[points,setPoints]=useState<number[][]>([]);
 const [areas,setAreas]=useState<Area[]>([]),[history,setHistory]=useState<{jobId:string;state:string;createdAt:string}[]>([]);
 const [start,setStart]=useState('2015-01-01'),[end,setEnd]=useState('2022-12-31'),[mode,setMode]=useState('CACHE');
 const [job,setJob]=useState<Job>(),[analysis,setAnalysis]=useState<RoadAnalysis>(),[selected,setSelected]=useState('');
 const [notice,setNotice]=useState('');
 const [error,setError]=useState(''),[busy,setBusy]=useState(false),[status,setStatus]=useState<ReviewStatus>('UNCERTAIN');
 const [candidates,setCandidates]=useState<Candidate[]>([]),[type,setType]=useState<DefectType>('POTHOLE'),[box,setBox]=useState<Box|null>(null),[confidence,setConfidence]=useState('');
 const item=analysis?.observations.find(o=>o.findingId===selected);
 useEffect(()=>{void auth?.getUser().then(u=>setToken(u&&!u.expired?u.access_token:''))},[]);
 useEffect(()=>{if(!token)return;let active=true;void request<Area[]>('/areas',token).then(a=>{if(active)setAreas(a)}).catch(e=>setError(e.message));return()=>{active=false}},[token]);
 useEffect(()=>{if(!token||!area){setHistory([]);return}let active=true;void request<typeof history>('/analyses?areaId='+encodeURIComponent(area.id),token).then(h=>{if(active)setHistory(h)}).catch(e=>setError(e.message));return()=>{active=false}},[token,area,job?.state]);
 useEffect(()=>{if(!job||!token||['SUCCEEDED','FAILED','CANCELLED'].includes(job.state))return;const timer=setTimeout(()=>void jobStatus(job.jobId,token).then(setJob).catch(e=>setError(e.message)),1800);return()=>clearTimeout(timer)},[job,token]);
 useEffect(()=>{if(job?.state!=='SUCCEEDED'||!token)return;let active=true;void request<RoadAnalysis>('/analyses/'+job.jobId,token).then(a=>{if(active){setAnalysis(a);setSelected(a.observations[0]?.findingId||'')}}).catch(e=>setError(e.message));return()=>{active=false}},[job?.state,job?.jobId,token]);
 useEffect(()=>{setStatus(item?.review?.status||'UNCERTAIN');setCandidates(item?.review?.candidates||[]);setBox(null);setConfidence('')},[item]);
 async function submit(){if(!token||!area){setError('Sign in and select an authorized area.');return}if(!start||!end||end<start){setError('Choose an ordered date range.');return}
  setBusy(true);setError('');setAnalysis(undefined);setSelected('');try{const a=await request<{jobId:string}>('/analyses',token,{method:'POST',headers:{'Idempotency-Key':crypto.randomUUID()},body:JSON.stringify({areaId:area.id,startDate:start,endDate:end,sourceMode:mode,maxImages:25})});setJob(await jobStatus(a.jobId,token))}catch(e){setError(e instanceof Error?e.message:'Submission failed')}finally{setBusy(false)}}
 function add(){const value=confidence===''?null:Number(confidence);if(!box||(value!==null&&(!Number.isFinite(value)||value<0||value>1))){setError('Draw a box and enter a confidence between 0 and 1 if provided.');return}
  setCandidates(c=>[...c,{type,box,confidence:value}]);setStatus('CANDIDATE');setBox(null);setConfidence('');setError('')}
 async function save(){if(!item)return;setBusy(true);setError('');try{await request('/observations/'+item.findingId+'/review',token,{method:'PUT',body:JSON.stringify({status,candidates:status==='CANDIDATE'?candidates:[],expectedVersion:item.review?.version||0})});const a=await request<RoadAnalysis>('/analyses/'+job!.jobId,token);setAnalysis(a);setNotice('Review saved. The latest review is shown below.')}catch(e){setError(e instanceof Error?e.message:'Review failed')}finally{setBusy(false)}}
 function selectArea(a:Area){setAreas(v=>[a,...v.filter(x=>x.id!==a.id)]);setArea(a);setJob(undefined);setAnalysis(undefined);setSelected('')}
 async function openAnalysis(id:string){setAnalysis(undefined);setSelected('');setError('');if(!id){setJob(undefined);return}try{setJob(await jobStatus(id,token))}catch(e){setError(e instanceof Error?e.message:'Unable to open analysis')}}
 return <main className="roads-page"><header className="page-heading"><div><h1>Road conditions</h1><p>Inspect dated street photographs and record visible road features.</p></div></header>
  <section className="panel"><h2>Photograph locations</h2><RoadMap observations={analysis?.observations||[]} selected={selected} area={area?.geometry} drawing={drawing} points={points} onPoint={p=>setPoints(v=>[...v,p])} onSelect={setSelected}/><p>Points mark camera locations. A defect may be elsewhere in the image.</p></section>
  <section className="panel roads-setup"><h2>Find photographs</h2><div className="roads-controls"><label>Area<select value={area?.id||''} onChange={e=>{const a=areas.find(x=>x.id===e.target.value);if(a)selectArea(a)}}><option value="">Select an authorized area</option>{areas.map(a=><option key={a.id} value={a.id}>{a.name}</option>)}</select></label><AoiSelector token={token} onSaved={selectArea} drawing={drawing} onDrawing={setDrawing} points={points} onPoints={setPoints}/>
   <label>From date<input type="date" value={start} onChange={e=>setStart(e.target.value)}/></label><label>To date<input type="date" value={end} onChange={e=>setEnd(e.target.value)}/></label>
   <label>Source<select value={mode} onChange={e=>setMode(e.target.value)}><option value="CACHE">Configured local Mapillary cache</option><option value="LIVE">Live Mapillary search</option></select></label>
   <button className="primary-button" disabled={!token||!area||busy} onClick={()=>void submit()}>{busy?'Submitting…':'Find street imagery'}</button></div></section>
  {area&&<section className="panel"><label>Previous analyses<select value={job?.jobId||''} onChange={e=>void openAnalysis(e.target.value)}><option value="">Select an analysis</option>{history.map(h=><option key={h.jobId} value={h.jobId}>{h.createdAt} · {h.state} · {h.jobId}</option>)}</select></label></section>}
  {error&&<p role="alert" className="community-error">{error}</p>}{notice&&<p role="status">{notice}</p>}{job&&<p role="status">Photograph search · {readable(job.state)}</p>}

  {analysis&&<section className="panel"><h2>Observation review</h2><p>{analysis.observations.length} photographs · {analysis.summary?.summary.near_duplicate_candidates.length||0} near-duplicate pairs for review</p>
   <label>Image<select value={selected} onChange={e=>setSelected(e.target.value)}><option value="">Select an image</option>{analysis.observations.map(o=><option key={o.findingId} value={o.findingId}>{o.observation.captured_at.slice(0,10)} · {o.observation.image_id}</option>)}</select></label>
   {item&&<><p>Captured {item.observation.captured_at.slice(0,10)} · {readable(item.observation.quality.status)}</p>
    <p><a href={item.observation.source_url} target="_blank" rel="noreferrer">{item.observation.attribution}</a> {item.observation.contributor_profile_url&&<> · <a href={item.observation.contributor_profile_url} target="_blank" rel="noreferrer">Contributor profile</a></>} · <a href={item.observation.license_url} target="_blank" rel="noreferrer">CC BY-SA 4.0</a></p>
    <ReviewImage item={item} token={token} box={box} setBox={setBox}/><p>Drag across a visible feature to mark it, or enter a box below.</p><BoxFields key={item.findingId} onChange={setBox}/>
    <SuggestionPanel analysis={item.observation.candidate_analysis} domain="roads" onAdd={c=>{if(candidates.length<20){setCandidates(v=>[...v,{type:c.type as DefectType,box:c.box,confidence:null}]);setStatus('CANDIDATE')}}}/>
    <div className="roads-controls"><label>Candidate type<select value={type} onChange={e=>setType(e.target.value as DefectType)}><option value="POTHOLE">Pothole</option><option value="CRACKING">Cracking</option><option value="SURFACE_DETERIORATION">Surface deterioration</option></select></label>
     <details><summary>Optional reviewer score</summary><label>Reviewer confidence (optional)<input type="number" min="0" max="1" step="0.1" value={confidence} onChange={e=>setConfidence(e.target.value)}/></label></details><button onClick={add} disabled={!box||candidates.length>=20}>Add marked candidate</button></div>
    <ul>{candidates.map((c,i)=><li key={i}>{readable(c.type)} · marked area <button onClick={()=>setCandidates(v=>v.filter((_,j)=>j!==i))}>Remove</button></li>)}</ul>
    <label>Review outcome<select value={status} onChange={e=>setStatus(e.target.value as ReviewStatus)}><option value="UNCERTAIN">Not enough evidence</option><option value="NOT_ROAD_SCENE">Road scene not visible</option><option value="NO_VISIBLE_DEFECT">No visible defect</option><option value="CANDIDATE">Candidate</option></select></label>
    {item.review&&<p>Latest review · version {item.review.version} · {readable(item.review.status)}</p>}<button disabled={busy||(status==='CANDIDATE'&&!candidates.length)} onClick={()=>void save()}>Save review</button><p>Saving requires the reviewer or administrator role.</p></>}
  </section>}
  {analysis&&<RoadComparison key={analysis.jobId} analysis={analysis} token={token}/>}
  <section className="panel"><h2>Interpretation</h2><p>Images show conditions at capture time. Quality and duplicate checks are heuristics. Human review is required for visible candidates. Historical comparisons require compatible viewpoints. Road segment association and engineering severity are unavailable.</p></section>
 </main>;
}
