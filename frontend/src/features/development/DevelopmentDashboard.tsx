import {ReliabilityDetails} from '../../components/ReliabilityDetails';
import {useEffect,useState} from 'react';
import {auth} from '../../services/auth';
import {DevelopmentMap,type Corners} from './DevelopmentMap';
import './development.css';

type Area={id:string;name:string};
type Project={id:string;areaId:string;name:string};
type Site={id:string;name:string;longitude:number;latitude:number};
type Milestone={id:string;name:string;version:number;targetDate:string;notes:string;timing?:string};
type Job={jobId:string;state:string;baselineDate?:string;eventDate?:string};
type Artifact={id:string;name:string;mediaType:string};
type Summary={candidate_coherence?:unknown;scenes:{id:string;datetime:string;provider?:string;license?:string}[];compatibility?:{daysBetween:number;relativeOrbitVerified:boolean;note:string};grid:{resolution_m:number[];crs:string};
  image_corners_wgs84:Corners;common_valid_coverage_percent:number;areas_m2:Record<string,number>;
  sensitivity:{threshold:number;stable:number;changed:number;built_up_candidate:number}[];limitations:string[]};
type Review={status:string;notes:string;version:number;photoArtifactId?:string};
type Detail={jobId:string;state:string;summary?:Summary;artifacts:Artifact[];reviews:Review[];photos?:{artifactId:string;attribution:string;authorizedBy:string}[];milestone?:Milestone};
async function api<T>(path:string,token:string,body?:unknown,method='POST'):Promise<T>{
  const r=await fetch('/api/v1/development'+path,{method:body?'POST':'GET',
    ...(body?{method,body:JSON.stringify(body)}:{}),
    headers:{Authorization:'Bearer '+token,...(body?{'Content-Type':'application/json','Idempotency-Key':crypto.randomUUID()}:{})}});
  if(!r.ok)throw new Error('Development request failed ('+r.status+').');
  return r.json() as Promise<T>;
}
export function DevelopmentDashboard(){
  const [token,setToken]=useState<string>(),[areas,setAreas]=useState<Area[]>([]),[projects,setProjects]=useState<Project[]>([]);
  const [project,setProject]=useState(''),[area,setArea]=useState(''),[name,setName]=useState(''),[sites,setSites]=useState<Site[]>([]);
  const [site,setSite]=useState(''),[siteName,setSiteName]=useState(''),[lon,setLon]=useState(''),[lat,setLat]=useState('');
  const [milestones,setMilestones]=useState<Milestone[]>([]),[milestone,setMilestone]=useState(''),[milestoneName,setMilestoneName]=useState(''),[targetDate,setTargetDate]=useState(''),[milestoneNotes,setMilestoneNotes]=useState('');
  const [baseline,setBaseline]=useState('2025-03-12'),[event,setEvent]=useState('2025-03-22'),[threshold,setThreshold]=useState('0.1');
  const [jobs,setJobs]=useState<Job[]>([]),[job,setJob]=useState(''),[detail,setDetail]=useState<Detail>();
  const [layers,setLayers]=useState<Record<string,string>>({}),[overlay,setOverlay]=useState(true);
  const [error,setError]=useState(''),[busy,setBusy]=useState(false),[reviewStatus,setReviewStatus]=useState('UNCERTAIN'),[notes,setNotes]=useState(''),[photo,setPhoto]=useState('');
  const [photoFile,setPhotoFile]=useState<File>(),[attribution,setAttribution]=useState(''),[authorized,setAuthorized]=useState(false);
  useEffect(()=>{void auth?.getUser().then(u=>setToken(u&&!u.expired?u.access_token:undefined))},[]);
  async function refresh(t:string){const [a,p]=await Promise.all([api<Area[]>('/areas',t),api<Project[]>('/projects',t)]);setAreas(a);setProjects(p)}
  useEffect(()=>{if(token)void refresh(token).catch(e=>setError(e.message))},[token]);
  useEffect(()=>{
    setSites([]);setMilestones([]);setMilestone('');setJobs([]);setJob('');setDetail(undefined);
    if(!token||!project)return;
    let active=true;
    void Promise.all([api<Site[]>('/projects/'+project+'/sites',token),api<Job[]>('/projects/'+project+'/analyses',token),api<Milestone[]>('/projects/'+project+'/milestones',token)])
      .then(([s,j,m])=>{if(active){setSites(s);setJobs(j);setMilestones(m)}}).catch(e=>{if(active)setError(e.message)});
    return()=>{active=false};
  },[token,project]);
  useEffect(()=>{
    setDetail(undefined);setLayers({});
    if(!token||!job)return;
    let active=true;const urls:string[]=[];
    const poll=async()=>{
      try{
        const d=await api<Detail>('/analyses/'+job,token);if(!active)return;
        setDetail(d);
        if(d.state==='SUCCEEDED'){
          const next:Record<string,string>={};
          for(const a of d.artifacts.filter(a=>['baseline-ndbi.png','event-ndbi.png','change-overlay.png'].includes(a.name))){
            const res=await fetch('/api/v1/artifacts/'+a.id+'/content',{headers:{Authorization:'Bearer '+token}});
            if(!res.ok)throw new Error('Artifact access failed ('+res.status+').');
            const url=URL.createObjectURL(await res.blob());urls.push(url);next[a.name]=url;
          }
          if(active)setLayers(next);return;
        }
        if(active&&!['FAILED','CANCELLED'].includes(d.state))timer=window.setTimeout(()=>void poll(),2000);
      }catch(e){if(active)setError(e instanceof Error?e.message:'Unable to load analysis.')}
    };
    let timer=0;void poll();
    return()=>{active=false;window.clearTimeout(timer);urls.forEach(u=>URL.revokeObjectURL(u))};
  },[token,job]);
  async function action(fn:()=>Promise<void>){setBusy(true);setError('');try{await fn()}catch(e){setError(e instanceof Error?e.message:'Request failed.')}finally{setBusy(false)}}
  const createProject=()=>action(async()=>{if(!token||!area||!name.trim())return;
    const p=await api<Project>('/projects',token,{areaId:area,name:name.trim()});await refresh(token);setProject(p.id);setName('')});
  const createSite=()=>action(async()=>{if(!token||!project||!siteName.trim()||!lon||!lat)return;
    const s=await api<Site>('/projects/'+project+'/sites',token,{name:siteName,longitude:Number(lon),latitude:Number(lat)});
    setSites(old=>[...old,s]);setSite(s.id);setSiteName('')});
  const createMilestone=()=>action(async()=>{if(!token||!project||!milestoneName.trim()||!targetDate)return;
    const m=await api<Milestone>('/projects/'+project+'/milestones',token,{name:milestoneName.trim(),targetDate,notes:milestoneNotes});
    setMilestones(old=>[m,...old]);setMilestone(m.id);setMilestoneName('');setMilestoneNotes('');
  });
  const submit=()=>action(async()=>{if(!token||!project)return;
    if(!baseline||!event||baseline>=event||!Number.isFinite(Number(threshold))||Number(threshold)<=0||Number(threshold)>1)throw new Error('Select ordered dates and a threshold in (0, 1].');
    const j=await api<Job>('/analyses',token,{projectId:project,siteId:site||null,milestoneId:milestone||null,baselineDate:baseline,eventDate:event,threshold:Number(threshold),maxCloudCover:20});
    setJobs(old=>[j,...old.filter(x=>x.jobId!==j.jobId)]);setJob(j.jobId)});
  const review=()=>action(async()=>{if(!token||!job||!notes.trim())return;
    await api('/analyses/'+job+'/review',token,{status:reviewStatus,notes,photoArtifactId:photo.trim()||null,expectedVersion:detail?.reviews[0]?.version||0},'PUT');
    setDetail(await api<Detail>('/analyses/'+job,token));setNotes('')});
  const attachPhoto=()=>action(async()=>{if(!token||!job||!photoFile||!authorized||!attribution.trim())return;
    if(photoFile.size>5*1024*1024)throw new Error('Photo must be at most 5 MiB.');
    const response=await fetch('/api/v1/development/analyses/'+job+'/photos',{method:'POST',body:photoFile,
      headers:{Authorization:'Bearer '+token,'Content-Type':'application/octet-stream',
        'X-Photo-Authorized':'true','X-Photo-Attribution':encodeURIComponent(attribution.trim())}});
    if(!response.ok)throw new Error('Photo upload failed ('+response.status+').');
    const saved=await response.json() as {artifactId:string};setPhoto(saved.artifactId);
    setPhotoFile(undefined);setAuthorized(false);setAttribution('');
    setDetail(await api<Detail>('/analyses/'+job,token));
  });
  const summary=detail?.summary;
  return <main className="development-page environmental-workspace"><header className="page-heading"><div><div className="eyebrow">Environmental intelligence</div>
    <h1>Landscape development</h1><p>Compare observed landscape changes and review possible built-up change.</p></div></header>
    {!token&&<p role="status">Sign in to access projects.</p>}{error&&<p role="alert">{error}</p>}
    <section className="panel"><h2>1. Choose a project</h2><div className="development-controls">
      <label>Project<select value={project} onChange={e=>{setProject(e.target.value);setSite('')}}><option value="">Select project</option>
        {projects.map(p=><option key={p.id} value={p.id}>{p.name}</option>)}</select></label>
      <label>Area for new project<select value={area} onChange={e=>setArea(e.target.value)}><option value="">Select area</option>{areas.map(a=><option key={a.id} value={a.id}>{a.name}</option>)}</select></label>
      <label>Project name<input value={name} maxLength={160} onChange={e=>setName(e.target.value)}/></label>
      <button disabled={busy||!token||!area||!name.trim()} onClick={()=>void createProject()}>Create project</button>
    </div>{project&&<div className="development-controls"><label>Site<select value={site} onChange={e=>setSite(e.target.value)}><option value="">Entire project AOI</option>{sites.map(s=><option key={s.id} value={s.id}>{s.name}</option>)}</select></label>
      <label>New site name<input value={siteName} onChange={e=>setSiteName(e.target.value)}/></label>
      <label>Longitude<input type="number" value={lon} onChange={e=>setLon(e.target.value)}/></label>
      <label>Latitude<input type="number" value={lat} onChange={e=>setLat(e.target.value)}/></label>
      <button disabled={busy||!siteName.trim()||!lon||!lat} onClick={()=>void createSite()}>Add site</button></div>}</section>
    {project&&<section className="panel"><h2>Project milestones</h2><div className="development-controls">
      <label>Milestone for comparison<select value={milestone} onChange={e=>setMilestone(e.target.value)}><option value="">No milestone</option>
        {milestones.map(m=><option key={m.id} value={m.id}>{m.name} · v{m.version} · {m.targetDate}</option>)}</select></label>
      <label>Milestone name<input value={milestoneName} maxLength={160} onChange={e=>setMilestoneName(e.target.value)}/></label>
      <label>Declared target date<input type="date" value={targetDate} onChange={e=>setTargetDate(e.target.value)}/></label>
      <label>Declaration notes<input value={milestoneNotes} maxLength={1000} onChange={e=>setMilestoneNotes(e.target.value)}/></label>
      <button disabled={busy||!milestoneName.trim()||!targetDate} onClick={()=>void createMilestone()}>Save milestone version</button>
    </div></section>}
    <section className="panel"><h2>2. Compare observations</h2><div className="development-controls">
      <label>Baseline date<input type="date" value={baseline} onChange={e=>setBaseline(e.target.value)}/></label>
      <label>Later date<input type="date" value={event} onChange={e=>setEvent(e.target.value)}/></label>
      <details className="environment-advanced"><summary>Advanced settings</summary><label>Change sensitivity<input type="number" min="0.01" max="1" step="0.01" value={threshold} onChange={e=>setThreshold(e.target.value)}/></label></details>
      <button disabled={busy||!token||!project} onClick={()=>void submit()}>Start comparison</button>
      <label>Saved analysis<select value={job} onChange={e=>setJob(e.target.value)}><option value="">Select analysis</option>
        {jobs.map(j=><option key={j.jobId} value={j.jobId}>{j.baselineDate||'New'} → {j.eventDate||'comparison'} · {j.state}</option>)}</select></label>
    </div>{detail?.state==='FAILED'&&<p role="alert">Comparison failed. Check the dates and project area, then try again.</p>}{detail&&<p role="status">Analysis {detail.state.toLowerCase().replaceAll("_"," ")}</p>}</section>
    {summary&&<section className="panel"><h2>3. Review landscape change</h2><p>These are exploratory candidates. Satellite change does not confirm construction or completion.</p>
      <p>{summary.scenes.map(s=>s.datetime.slice(0,10)).join(' → ')} · {summary.grid.resolution_m[0]} m · {summary.grid.crs}</p>
      <p>Common valid coverage {summary.common_valid_coverage_percent.toFixed(2)}%</p>
      <ReliabilityDetails groups={[{label:"Candidate spatial coherence",value:summary.candidate_coherence}]}/>
      {summary.compatibility&&<p>{summary.compatibility.daysBetween} days between requested observations · {summary.compatibility.relativeOrbitVerified?'Relative orbit matched':'Relative orbit unverified'} · {summary.compatibility.note}</p>}
      <label><input type="checkbox" checked={overlay} onChange={e=>setOverlay(e.target.checked)}/> Show change overlay</label>
      <div className="development-maps"><div><h3>Earlier observation</h3><DevelopmentMap label="Earlier observation map" image={layers['baseline-ndbi.png']} overlay={overlay?layers['change-overlay.png']:undefined} corners={summary.image_corners_wgs84}/></div>
      <div><h3>Later observation</h3><DevelopmentMap label="Later observation map" image={layers['event-ndbi.png']} overlay={overlay?layers['change-overlay.png']:undefined} corners={summary.image_corners_wgs84}/></div></div>
      {detail?.milestone&&<p>Declared milestone {detail.milestone.name} v{detail.milestone.version} · {detail.milestone.targetDate} · {detail.milestone.timing?.replaceAll('_',' ')}. Timing is not evidence of completion.</p>}
      <p>Map legend: green — stable, amber — observed change, red — built-up candidate, gray — unknown.</p>
      <ul>{Object.entries(summary.areas_m2).map(([k,v])=><li key={k}>{k.replaceAll('_',' ')} · {v.toLocaleString()} m²</li>)}</ul>
      <details className="environment-advanced"><summary>Change sensitivity</summary><table><thead><tr><th>Threshold</th><th>Changed m²</th><th>Candidate m²</th></tr></thead>
        <tbody>{summary.sensitivity.map(s=><tr key={s.threshold}><td>{s.threshold}</td><td>{s.changed}</td><td>{s.built_up_candidate}</td></tr>)}</tbody></table></details>
      <ul>{summary.limitations.map(l=><li key={l}>{l}</li>)}</ul>
      <h3>Sources and downloads</h3><ul>{summary.scenes.map(s=><li key={s.id}>{s.id} · {s.datetime} · {s.provider} · {s.license}</li>)}</ul>
      {detail?.artifacts.map(a=><a key={a.id} href="#" onClick={e=>{e.preventDefault();if(!token)return;void fetch('/api/v1/artifacts/'+a.id+'/content',{headers:{Authorization:'Bearer '+token}}).then(r=>{if(!r.ok)throw new Error('Download failed');return r.blob()}).then(blob=>{const u=URL.createObjectURL(blob);const link=document.createElement('a');link.href=u;link.download=a.name;link.click();window.setTimeout(()=>URL.revokeObjectURL(u),1000)}).catch(err=>setError(err.message))}}> {a.name} </a>)}
      <h3>Human review</h3><p>Review requires the reviewer or administrator role.</p>
      <label>Review outcome<select value={reviewStatus} onChange={e=>setReviewStatus(e.target.value)}><option>UNCERTAIN</option><option>CANDIDATE</option><option>NO_VISIBLE_CHANGE</option></select></label>
      <input aria-label="Review notes" value={notes} maxLength={1000} onChange={e=>setNotes(e.target.value)}/>
      <label>Site photograph (optional)<input type="file" accept="image/jpeg,image/png" onChange={e=>setPhotoFile(e.target.files?.[0])}/></label>
      <label>Photo attribution<input value={attribution} maxLength={300} onChange={e=>setAttribution(e.target.value)}/></label>
      <label><input type="checkbox" checked={authorized} onChange={e=>setAuthorized(e.target.checked)}/> I am authorized to share this site photo</label>
      <button disabled={busy||!photoFile||!authorized||!attribution.trim()} onClick={()=>void attachPhoto()}>Attach photo</button>
      <label>Photo artifact ID (optional)<input value={photo} onChange={e=>setPhoto(e.target.value)} placeholder="Artifact UUID"/></label>
      <button disabled={busy||!notes.trim()} onClick={()=>void review()}>Save review</button>
      {detail?.photos?.map(p=><p key={p.artifactId}>Site photo {p.artifactId} · {p.attribution}</p>)}
      {detail?.reviews.map(r=><p key={r.version}>{r.status} · {r.notes}</p>)}
    </section>}
  </main>
}
