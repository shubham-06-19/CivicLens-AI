import {useEffect,useState} from 'react';
import {auth} from '../../services/auth';
import './IntelligenceDashboard.css';

type Area={id:string;name:string};
type Source={evidenceId:string;observationId?:string;artifactId?:string;sourceId?:string;observedAt?:string;license?:string};
type Citation={findingId:string;jobId:string;areaId:string;domain:string;status:string;coverage:number;algorithm:string;version:string;uncertainty?:unknown;sources:Source[]};
type Answer={id:string;question:string;mode:string;answer:string;abstained:boolean;citations:Citation[];limitations:string[]};
type History={id:string;question:string;createdAt:string};

async function request<T>(path:string,token:string,body?:unknown):Promise<T>{
  const response=await fetch('/api/v1/intelligence'+path,{method:body?'POST':'GET',
    headers:{Authorization:'Bearer '+token,...(body?{'Content-Type':'application/json'}:{})},
    ...(body?{body:JSON.stringify(body)}:{})});
  if(!response.ok) throw new Error('Intelligence request failed ('+response.status+').');
  return response.json() as Promise<T>;
}
export function IntelligenceDashboard(){
  const [token,setToken]=useState<string>(),[areas,setAreas]=useState<Area[]>([]),[area,setArea]=useState('');
  const [additional,setAdditional]=useState<string[]>([]);
  const [question,setQuestion]=useState(''),[answer,setAnswer]=useState<Answer>(),[history,setHistory]=useState<History[]>([]);
  const [error,setError]=useState(''),[busy,setBusy]=useState(false);
  useEffect(()=>{void auth?.getUser().then(u=>setToken(u&&!u.expired?u.access_token:undefined))},[]);
  useEffect(()=>{
    if(!token)return;
    let active=true;
    void request<Area[]>('/areas',token).then(rows=>{if(active){setAreas(rows);setArea(rows[0]?.id||'')}})
      .catch(e=>{if(active)setError(String(e.message))});
    return()=>{active=false};
  },[token]);
  useEffect(()=>{
    setAnswer(undefined);setHistory([]);
    if(!token||!area)return;
    let active=true;
    void request<History[]>('/queries?areaId='+encodeURIComponent(area),token)
      .then(rows=>{if(active)setHistory(rows)}).catch(e=>{if(active)setError(String(e.message))});
    return()=>{active=false};
  },[token,area]);
  async function submit(e:React.FormEvent){
    e.preventDefault(); if(!token||!area||!question.trim())return;
    setBusy(true);setError('');
    try{
      const result=await request<Answer>('/queries',token,{areaId:area,additionalAreaIds:additional.filter(id=>id!==area),question:question.trim()});
      setAnswer(result);
      setHistory(await request<History[]>('/queries?areaId='+encodeURIComponent(area),token));
    }catch(e){setError(e instanceof Error?e.message:'Query failed.')}finally{setBusy(false)}
  }
  async function open(id:string){
    if(!token)return;
    try{setError('');setAnswer(await request<Answer>('/queries/'+encodeURIComponent(id),token))}
    catch(e){setError(e instanceof Error?e.message:'Unable to open query.')}
  }
  async function download(path:string,name:string){
    if(!token)return;
    try{
      const response=await fetch(path,{headers:{Authorization:'Bearer '+token}});
      if(!response.ok)throw new Error('Download failed ('+response.status+').');
      const url=URL.createObjectURL(await response.blob());
      const a=document.createElement('a');a.href=url;a.download=name;a.click();
      window.setTimeout(()=>URL.revokeObjectURL(url),1000);
    }catch(e){setError(e instanceof Error?e.message:'Download failed.')}
  }
  return <div className="intelligence-page">
    <header className="page-heading"><div><div className="eyebrow">EVIDENCE WORKSPACE</div><h1>AI Intelligence</h1>
      <p>Ask questions about authorized observations and inspect their evidence.</p></div></header>
    {!token&&<p role="status">Sign in to access your areas and findings.</p>}
    <section className="panel"><form onSubmit={e=>void submit(e)}>
      <label htmlFor="intelligence-area">Area of interest</label>
      <select id="intelligence-area" value={area} disabled={busy||!token} onChange={e=>setArea(e.target.value)}>
        {!areas.length&&<option value="">No authorized areas available</option>}
        {areas.map(a=><option key={a.id} value={a.id}>{a.name}</option>)}
      </select>
      <fieldset><legend>Compare or summarize additional areas</legend>
        {areas.filter(a=>a.id!==area).map(a=><label key={a.id}><input type="checkbox"
          checked={additional.includes(a.id)} disabled={!additional.includes(a.id)&&additional.filter(id=>id!==area).length>=3}
          onChange={e=>setAdditional(old=>e.target.checked?[...old,a.id]:old.filter(id=>id!==a.id))}/> {a.name}</label>)}
      </fieldset>
      <label htmlFor="intelligence-question">Question</label>
      <textarea id="intelligence-question" value={question} maxLength={1000} onChange={e=>setQuestion(e.target.value)}
        placeholder="Summarize water, flood, heat and atmosphere findings"/>
      <button className="primary-button" disabled={!token||!area||!question.trim()||busy}>{busy?'Reviewing evidence…':'Ask question'}</button>
    </form></section>
    {error&&<p role="alert">{error}</p>}
    {answer&&<section className="panel" aria-label="Answer"><h2>Evidence summary</h2>
      <p><strong>{answer.mode==='DETERMINISTIC'?'Deterministic summary':'Local model ordering'}</strong></p>
      <p>{answer.answer}</p>{answer.abstained&&<p>Available evidence does not support an answer.</p>}
      <h3>Limitations</h3><ul>{answer.limitations.map(l=><li key={l}>{l}</li>)}</ul>
      <h3>Sources</h3>{answer.citations.map(c=><article key={c.findingId} className="intelligence-source">
        <strong>{c.domain} · {c.status}</strong><p>Coverage {(c.coverage*100).toFixed(2)}% · {c.algorithm} {c.version}</p>
        {c.uncertainty!=null&&<details><summary>Stored uncertainty</summary><pre>{JSON.stringify(c.uncertainty,null,2)}</pre></details>}
        <p>Area {c.areaId} · Finding {c.findingId} · Job {c.jobId}</p>
        <button onClick={()=>void download('/api/v1/findings/'+c.findingId,'finding-'+c.findingId+'.json')}>Finding JSON</button>
        {c.sources.filter(s=>s.observationId).map(s=><p key={s.evidenceId}>
          {s.sourceId} · {s.observedAt?.slice(0,10)} · {s.license}{' '}
          <button onClick={()=>void download('/api/v1/evidence/'+s.evidenceId,'evidence-'+s.evidenceId+'.json')}>Evidence</button>
        </p>)}
        {c.sources.filter(s=>s.artifactId).map(s=><button key={s.evidenceId} onClick={()=>void download('/api/v1/artifacts/'+s.artifactId+'/content','artifact-'+s.artifactId)}>Artifact {s.artifactId?.slice(0,8)}</button>)}
      </article>)}
      <button className="primary-button" onClick={()=>void download('/api/v1/intelligence/queries/'+answer.id+'/report','civiclens-'+answer.id+'.txt')}>Download report</button>
    </section>}
    <section className="panel"><h2>Query history</h2>{history.length?history.map(h=><p key={h.id}>
      <button onClick={()=>void open(h.id)}>{h.question}</button> <small>{h.createdAt.slice(0,10)}</small>
    </p>):<p>No saved queries for this area.</p>}</section>
  </div>;
}
