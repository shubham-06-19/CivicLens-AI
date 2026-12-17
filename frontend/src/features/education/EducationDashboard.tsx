import {readable} from './reviewLabels';
import {SuggestionPanel,BoxFields} from './ReviewTools';
import {useEffect,useRef,useState,type PointerEvent as PointerEventReact,type FormEvent} from 'react';
import {auth} from '../../services/auth';
import {categories,defects,normalizedBox,type Box,type Candidate,type Facility,type Photo,type Inspection,type Pair} from './educationTypes';
import './education.css';

const base=(import.meta.env.VITE_API_BASE_URL||'').replace(/\/$/,'');
async function api<T>(path:string,token:string,init:RequestInit={}):Promise<T>{
  const response=await fetch(base+'/api/v1/education'+path,{...init,headers:{Authorization:'Bearer '+token,...init.headers}});
  if(response.status===409&&path.endsWith('/reviews'))throw new Error('This review changed. Refresh records before saving.');
  if(!response.ok){const problem=await response.json().catch(()=>({}));throw new Error(problem.detail||problem.title||'Education request failed ('+response.status+')')}
  if(response.status===204 || response.headers.get('content-length')==='0') return undefined as T;
  const body=await response.text();return (body?JSON.parse(body):undefined) as T;
}
const post=(value:unknown):RequestInit=>({method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(value)});
const encode=(value:unknown)=>btoa(Array.from(new TextEncoder().encode(JSON.stringify(value)),b=>String.fromCharCode(b)).join(''))
  .replace(/\+/g,'-').replace(/\//g,'_').replace(/=+$/,'');
function PhotoView({photo,token,onBox,box}:{photo:Photo;token:string;onBox?:(box:Box|null)=>void;box?:Box|null}){
  const [url,setUrl]=useState(''),[error,setError]=useState('');
  const start=useRef<[number,number]|null>(null);
  useEffect(()=>{let active=true,objectUrl='';setUrl('');setError('');
    if(photo.privacyState==='REJECTED')return;
    void fetch(base+'/api/v1/education/photos/'+photo.id+'/content',{headers:{Authorization:'Bearer '+token}})
      .then(r=>{if(!r.ok)throw new Error('Photograph access denied or unavailable');return r.blob()})
      .then(blob=>{objectUrl=URL.createObjectURL(blob);if(active)setUrl(objectUrl);else URL.revokeObjectURL(objectUrl)})
      .catch(e=>{if(active)setError(e.message)});
    return()=>{active=false;if(objectUrl)URL.revokeObjectURL(objectUrl)};
  },[photo.id,photo.privacyState,token]);
  const position=(e:PointerEventReact<HTMLDivElement>):[number,number]=>{const r=e.currentTarget.getBoundingClientRect();return [(e.clientX-r.left)/r.width,(e.clientY-r.top)/r.height]};
  return <figure>{error&&<p role="alert" className="community-error">{error}</p>}{url&&<div className="education-image"
    onPointerDown={e=>{if(onBox){start.current=position(e);e.currentTarget.setPointerCapture(e.pointerId)}}}
    onPointerMove={e=>{if(start.current&&onBox)onBox(normalizedBox(...start.current,...position(e))) }}
    onPointerUp={e=>{if(start.current&&onBox){onBox(normalizedBox(...start.current,...position(e)));start.current=null}}}
    onPointerCancel={()=>{start.current=null}}>
    <img src={url} alt={'Facility photograph '+photo.viewpoint} draggable={false}/>
    {box&&<span style={{left:box.x*100+'%',top:box.y*100+'%',width:box.width*100+'%',height:box.height*100+'%'}}/>}
  </div>}<figcaption>{photo.capturedAt.slice(0,10)} · {photo.category} · {photo.viewpoint} · {photo.attribution} · {photo.license}
    {photo.sourceUrl&&<a href={photo.sourceUrl} target="_blank" rel="noreferrer"> Source</a>}</figcaption></figure>;
}

export function EducationDashboard(){
  const [notice,setNotice]=useState('');
  const [token,setToken]=useState(''),[areas,setAreas]=useState<{id:string;name:string}[]>([]),[facilities,setFacilities]=useState<Facility[]>([]);
  const [facilityId,setFacilityId]=useState(''),[photos,setPhotos]=useState<Photo[]>([]),[inspections,setInspections]=useState<Inspection[]>([]);
  const [pairs,setPairs]=useState<Pair[]>([]),[summary,setSummary]=useState<{reviewedObservations:{photoId:string;category:string;disposition:string;version:number}[]}>({reviewedObservations:[]});
  const [selected,setSelected]=useState(''),[pair,setPair]=useState(0),[refresh,setRefresh]=useState(0),[error,setError]=useState(''),[busy,setBusy]=useState(false);
  const [areaId,setAreaId]=useState(''),[name,setName]=useState(''),[declared,setDeclared]=useState(''),[subject,setSubject]=useState('');
  const [file,setFile]=useState<File|null>(null),[category,setCategory]=useState<string>('CLASSROOM'),[viewpoint,setViewpoint]=useState('');
  const [captured,setCaptured]=useState(''),[attribution,setAttribution]=useState(''),[license,setLicense]=useState(''),[source,setSource]=useState('');
  const [authorized,setAuthorized]=useState(false),[privacy,setPrivacy]=useState(false),[disposition,setDisposition]=useState('UNCERTAIN');
  const [comparison,setComparison]=useState('UNASSESSED'),[reason,setReason]=useState(''),[defect,setDefect]=useState<string>(defects[0]);
  const [box,setBox]=useState<Box|null>(null),[candidates,setCandidates]=useState<Candidate[]>([]);
  const [similar,setSimilar]=useState<{photoId:string;exact:boolean;phashDistance:number;cosine:number|null}[]|null>(null);
  const photo=photos.find(p=>p.id===selected);
  const inspection=inspections.find(i=>i.photoId===selected&&i.result);
  const latest=inspection?.reviews[0];
  const latestRef=useRef(latest); latestRef.current=latest;
  useEffect(()=>{void auth?.getUser().then(u=>setToken(u&&!u.expired?u.access_token:''))},[]);
  useEffect(()=>{if(!token)return;let active=true;
    void Promise.all([api<{id:string;name:string}[]>('/areas',token),api<Facility[]>('/facilities',token)])
      .then(([a,f])=>{if(active){setAreas(a);setFacilities(f)}}).catch(e=>{if(active)setError(e.message)});
    return()=>{active=false};
  },[token,refresh]);
  useEffect(()=>{if(!token||!facilityId){setPhotos([]);setInspections([]);setPairs([]);setSummary({reviewedObservations:[]});return}
    let active=true;
    void Promise.all([api<Photo[]>('/facilities/'+facilityId+'/photos',token),api<Inspection[]>('/facilities/'+facilityId+'/inspections',token),
      api<Pair[]>('/facilities/'+facilityId+'/comparison-candidates',token),api<typeof summary>('/facilities/'+facilityId+'/summary',token)])
      .then(([p,i,c,s])=>{if(active){setPhotos(p);setInspections(i);setPairs(c);setSummary(s)}}).catch(e=>{if(active)setError(e.message)});
    return()=>{active=false};
  },[token,facilityId,refresh]);
  useEffect(()=>{if(!inspections.some(i=>['QUEUED','RUNNING','RETRY_WAIT'].includes(i.state)))return;
    const t=setTimeout(()=>setRefresh(v=>v+1),2500);return()=>clearTimeout(t)},[inspections]);
  useEffect(()=>{const review=latestRef.current;setDisposition(review?.disposition||'UNCERTAIN');setComparison(review?.declaredComparison||'UNASSESSED');
    setReason(review?.reason||'');setCandidates(review?.candidates||[]);setBox(null);setPrivacy(false);setSimilar(null)},[selected,latest?.version]);
  async function act(fn:()=>Promise<void>){setBusy(true);setError('');setNotice('');try{await fn();setNotice('Changes saved.');setRefresh(v=>v+1)}catch(e){setError(e instanceof Error?e.message:'Request failed')}finally{setBusy(false)}}
  function create(e:FormEvent){e.preventDefault();void act(async()=>{const f=await api<Facility>('/facilities',token,post({areaId,name,declaredConditions:declared}));
    setFacilityId(f.id);setName('');setDeclared('');setSelected('')})}
  function upload(e:FormEvent){e.preventDefault();if(!file||!authorized)return;void act(async()=>{
    if(file.size>10*1024*1024)throw new Error('Image exceeds 10 MiB');
    const metadata={category,viewpoint,capturedAt:new Date(captured).toISOString(),attribution,license,sourceUrl:source||null,
      authorizationBasis:'Facility-authorized, facility-only submission confirmed by uploader',facilityOnlyAuthorized:true};
    const p=await api<{id:string}>('/facilities/'+facilityId+'/photos',token,{method:'POST',
      headers:{'Content-Type':'application/octet-stream','X-Education-Metadata':encode(metadata)},body:file});
    setSelected(p.id);setFile(null);setAuthorized(false);
  })}
  function privacyReview(state:string){if(!photo)return;void act(async()=>{await api('/photos/'+photo.id+'/privacy-review',token,post({state,noPeopleConfirmed:privacy}))})}
  function inspect(){if(!photo)return;void act(async()=>{await api('/photos/'+photo.id+'/inspections',token,{method:'POST',headers:{'Idempotency-Key':crypto.randomUUID()}})})}
  function save(){if(!inspection)return;void act(async()=>{await api('/inspections/'+inspection.jobId+'/reviews',token,
    post({disposition,candidates:disposition==='CANDIDATE'?candidates:[],declaredComparison:comparison,reason,expectedVersion:latest?.version||0}))})}
  const activePair=pairs[pair];
  return <main className="education-page"><header><h1>School facilities</h1>
    <p>Inspect authorized facility-only photographs. Images cannot establish structural safety, compliance, attendance or learning outcomes.</p></header>
    {!token&&<p role="status">Sign in to access authorized facilities.</p>}{error&&<p role="alert" className="community-error">{error}</p>}{notice&&<p role="status">{notice}</p>}
    <section className="panel"><h2>Facilities</h2><label>Facility<select value={facilityId} onChange={e=>{setFacilityId(e.target.value);setSelected('');setPair(0)}}>
      <option value="">Select a facility</option>{facilities.map(f=><option key={f.id} value={f.id}>{f.name}</option>)}</select></label>
      <details><summary>Register a facility</summary><form onSubmit={create}><label>Authorized area<select required value={areaId} onChange={e=>setAreaId(e.target.value)}><option value="">Select area</option>
        {areas.map(a=><option key={a.id} value={a.id}>{a.name}</option>)}</select></label>
        <label>Name<input required maxLength={160} value={name} onChange={e=>setName(e.target.value)}/></label>
        <label>Declared facility information<textarea required maxLength={1000} value={declared} onChange={e=>setDeclared(e.target.value)}/></label>
        <button disabled={!token||busy}>Register</button></form></details>
    </section>
    {facilityId&&<>
    <section className="panel"><h2>Facility photographs</h2><p>Upload only facility photographs without people. An independent reviewer must approve privacy before processing.</p>
      <form onSubmit={upload}><label>JPEG or PNG<input type="file" accept="image/jpeg,image/png" required onChange={e=>setFile(e.target.files?.[0]||null)}/></label>
      <label>Category<select value={category} onChange={e=>setCategory(e.target.value)}>{categories.map(c=><option key={c}>{c}</option>)}</select></label>
      <label>Viewpoint identifier<input required pattern="[a-zA-Z0-9_-]{1,80}" value={viewpoint} onChange={e=>setViewpoint(e.target.value)}/></label>
      <label>Captured at<input type="datetime-local" required value={captured} onChange={e=>setCaptured(e.target.value)}/></label>
      <label>Attribution<input required maxLength={500} value={attribution} onChange={e=>setAttribution(e.target.value)}/></label>
      <label>License or authorization<input required maxLength={200} value={license} onChange={e=>setLicense(e.target.value)}/></label>
      <label>Source URL (optional)<input type="url" value={source} onChange={e=>setSource(e.target.value)}/></label>
      <label><input type="checkbox" checked={authorized} onChange={e=>setAuthorized(e.target.checked)}/> I am authorized to submit this facility-only image and it contains no people.</label>
      <button disabled={!file||!authorized||busy}>Submit for privacy review</button></form>
      <label>Photograph<select value={selected} onChange={e=>setSelected(e.target.value)}><option value="">Select photograph</option>
      {photos.map(p=><option key={p.id} value={p.id}>{p.capturedAt.slice(0,10)} · {p.category} · {p.viewpoint} · {p.privacyState}</option>)}</select></label>
      {photo&&<>{photo.privacyState!=='REJECTED'?<PhotoView photo={photo} token={token} onBox={inspection?setBox:undefined} box={box}/>:<p>Photograph rejected during privacy review. Image access is unavailable.</p>}
        <p>Privacy review · {readable(photo.privacyState)}</p>
        {photo.privacyState==='PENDING'&&<><label><input type="checkbox" checked={privacy} onChange={e=>setPrivacy(e.target.checked)}/> I inspected the image and confirm no people are visible.</label>
          <button disabled={!privacy||busy} onClick={()=>privacyReview('APPROVED')}>Approve privacy</button>
          <button disabled={busy} onClick={()=>privacyReview('REJECTED')}>Reject</button></>}
        {photo.privacyState==='APPROVED'&&<><button disabled={busy} onClick={inspect}>Process photograph</button>
          <button disabled={busy||!inspection} onClick={()=>void act(async()=>setSimilar(await api('/facilities/'+facilityId+'/similarity?photoId='+photo.id,token)))}>Find similar observations</button></>}
        {similar&&<ul>{similar.map(s=><li key={s.photoId}><button onClick={()=>setSelected(s.photoId)}>Open {s.photoId}</button> · exact {String(s.exact)} · pHash {s.phashDistance} · cosine {s.cosine?.toFixed(3)??'unavailable'}</li>)}</ul>}
      </>}
      <button onClick={()=>setRefresh(v=>v+1)}>Refresh records</button>
    </section>
    <section className="panel"><h2>Inspection and annotation</h2>
      {inspections.filter(i=>i.photoId===selected).map(i=><p key={i.jobId}>{i.jobId} · {i.state}</p>)}
      {inspection&&<><p>Photo check · {readable(inspection.result?.quality.status||'Pending')}</p><details><summary>Technical image details</summary><p>{inspection.result?.quality.reasons.join(', ')} · Similarity {inspection.result?.embedding_model.status}</p></details>
        <p>Draw a box on the photograph or enter its position below.</p><BoxFields key={selected} onChange={setBox}/>
        <SuggestionPanel analysis={inspection.result?.candidate_analysis} domain="education" onAdd={c=>{if(candidates.length<20){setCandidates(v=>[...v,{type:c.type,box:c.box}]);setDisposition('CANDIDATE')}}}/>
        <label>Candidate type<select value={defect} onChange={e=>setDefect(e.target.value)}>{defects.map(d=><option key={d} value={d}>{readable(d)}</option>)}</select></label>
        <button disabled={!box||candidates.length>=20} onClick={()=>{if(box){setCandidates(c=>[...c,{type:defect,box}]);setDisposition('CANDIDATE');setBox(null)}}}>Add annotation</button>
        <ul>{candidates.map((c,i)=><li key={i}>{readable(c.type)} · marked area <button onClick={()=>setCandidates(v=>v.filter((_,j)=>j!==i))}>Remove</button></li>)}</ul>
        <label>Disposition<select value={disposition} onChange={e=>setDisposition(e.target.value)}>{['UNCERTAIN','NO_VISIBLE_DEFECT','CANDIDATE'].map(d=><option key={d} value={d}>{readable(d)}</option>)}</select></label>
        <label>Declared information comparison<select value={comparison} onChange={e=>setComparison(e.target.value)}>{['UNASSESSED','AGREES','DISCREPANCY'].map(d=><option key={d} value={d}>{readable(d)}</option>)}</select></label>
        <label>Review reason<textarea required value={reason} maxLength={1000} onChange={e=>setReason(e.target.value)}/></label>
        <button disabled={busy||!reason.trim()||(disposition==='CANDIDATE'&&!candidates.length)} onClick={save}>Save review version {(latest?.version||0)+1}</button>
        <p>Reviewer or administrator role required.</p>
        <ul>{inspection.reviews.map(r=><li key={r.version}>Version {r.version} · {readable(r.disposition)} · {r.reason} · {r.reviewer}</li>)}</ul>
      </>}
    </section>
    <section className="panel"><h2>Evidence-backed condition summary</h2><p>Latest human review per photograph. Unreviewed conditions remain unknown.</p>
      <ul>{summary.reviewedObservations.map(s=><li key={s.photoId}>{s.category} · {s.disposition} · v{s.version} <button onClick={()=>setSelected(s.photoId)}>View evidence</button></li>)}</ul>
    </section>
    <section className="panel"><h2>Historical photograph comparison</h2><p>Matching viewpoint labels and dates suggest pairs. Confirm the actual viewpoint before interpreting differences.</p>
      {pairs.length?<><select value={pair} onChange={e=>setPair(Number(e.target.value))}>{pairs.map((p,i)=><option key={i} value={i}>{p.viewpoint} · {p.earlierAt.slice(0,10)} / {p.laterAt.slice(0,10)}</option>)}</select>
        <div className="education-pair">{[activePair?.earlierPhotoId,activePair?.laterPhotoId].map(id=>{const p=photos.find(x=>x.id===id);return p?<PhotoView key={p.id} photo={p} token={token}/>:null})}</div></>:<p>No comparable approved views available.</p>}
    </section>
    <section className="panel"><h2>Facility reviewer access</h2><form onSubmit={e=>{e.preventDefault();void act(async()=>{await api('/facilities/'+facilityId+'/reviewers',token,post({subject}));setSubject('')})}}>
      <label>Identity provider subject<input required value={subject} onChange={e=>setSubject(e.target.value)}/></label><button disabled={busy}>Grant reviewer access</button>
      <button type="button" disabled={!subject||busy} onClick={()=>void act(async()=>{await api('/facilities/'+facilityId+'/reviewers/'+encodeURIComponent(subject),token,{method:'DELETE'});setSubject('')})}>Revoke access</button>
    </form></section></>}
  </main>;
}
