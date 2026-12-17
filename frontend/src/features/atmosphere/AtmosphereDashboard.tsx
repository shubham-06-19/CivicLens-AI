import {SavedAnalyses} from '../../components/SavedAnalyses';
import {downloadArtifact} from './downloadArtifact';
import {api} from '../../services/api';
import {useAuthorizedAreas} from './useAuthorizedAreas';
import {ReliabilityDetails} from '../../components/ReliabilityDetails';
import {lazy,Suspense,useEffect,useState} from 'react';
import {LocationPicker} from '../../components/LocationPicker';
import {State} from '../../components/States';
import {auth} from '../../services/auth';
import type {Area,Job} from '../../types/api';
import {validAtmosphereDates} from './dateValidation';
import './AtmosphereDashboard.css';

type Accepted={jobId:string;state:string;statusUrl:string;correlationId:string};
type Collection=GeoJSON.FeatureCollection;
type Finding={id:string;values?:Record<string,unknown>;coverage?:number;uncertainty?:Record<string,unknown>;provenance?:{evidenceId?:string}[]};
const AtmosphereMap=lazy(()=>import('./AtmosphereMap').then(m=>({default:m.AtmosphereMap})));
const today=new Date().toISOString().slice(0,10);
const defaultDate='2025-10-17';

export function AtmosphereDashboard(){
  const [token,setToken]=useState<string>(),[area,setArea]=useState<Area>();
  const {areas,setAreas,loading,areaError}=useAuthorizedAreas(token);
  const [drawing,setDrawing]=useState(false),[points,setPoints]=useState<number[][]>([]);
  const [observationDate,setObservationDate]=useState(defaultDate),[comparisonDate,setComparisonDate]=useState('2025-10-01');
  const [accepted,setAccepted]=useState<Accepted>(),[job,setJob]=useState<Job>();
  const [finding,setFinding]=useState<Finding>(),[features,setFeatures]=useState<Collection>();
  const [error,setError]=useState(''),[busy,setBusy]=useState(false),[downloads,setDownloads]=useState<{id:string;name:string}[]>([]);
  useEffect(()=>{void auth?.getUser().then(u=>setToken(u&&!u.expired?u.access_token:undefined))},[]);
  useEffect(()=>{
    if(!accepted||!token||['SUCCEEDED','FAILED','CANCELLED'].includes(job?.state||''))return;
    const poll=async()=>{try{const r=await fetch('/api/v1/jobs/'+encodeURIComponent(accepted.jobId),{headers:{Authorization:'Bearer '+token}});if(!r.ok)throw new Error('Job status returned HTTP '+r.status);const next=await r.json() as Job;setJob(next);if(next.state==='SUCCEEDED'&&area){const fr=await fetch('/api/v1/areas/'+area.id+'/findings',{headers:{Authorization:'Bearer '+token}});if(fr.ok){const all=await fr.json() as Collection;const match=all.features.find(f=>f.properties?.domain==='atmosphere');if(match?.geometry)setFeatures({type:'FeatureCollection',features:[match]});if(match?.id){const detail=await fetch('/api/v1/findings/'+match.id,{headers:{Authorization:'Bearer '+token}});if(detail.ok)setFinding(await detail.json() as Finding)}}}}catch(e){setError(e instanceof Error?e.message:'Could not retrieve analysis status')}};
    void poll();const id=window.setInterval(()=>void poll(),2500);return()=>window.clearInterval(id);
  },[accepted,token,job?.state,area]);
  function selectArea(a?:Area){setArea(a);setAccepted(undefined);setJob(undefined);setFinding(undefined);setFeatures(undefined);setDownloads([]);setError('')}
  const submit=async(e:React.FormEvent)=>{e.preventDefault();setError('');setFinding(undefined);setFeatures(undefined);setDownloads([]);
    if(!token){setError('Sign in to submit an atmospheric analysis.');return}
    if(!area){setError('Select an authorized area of interest.');return}
    if(!validAtmosphereDates(observationDate,comparisonDate,today)){setError('Choose valid past dates no more than 366 days apart.');return}
    setBusy(true);try{const response=await fetch('/api/v1/atmosphere/analyses',{method:'POST',headers:{'Content-Type':'application/json','Authorization':'Bearer '+token,'Idempotency-Key':crypto.randomUUID()},body:JSON.stringify({areaId:area.id,product:'AEROSOL_OPTICAL_THICKNESS',observationDate,comparisonDate:comparisonDate||null})});if(!response.ok){const body=await response.json().catch(()=>({title:'Request failed'}));throw new Error(body.detail||body.title||'HTTP '+response.status)}const body=await response.json() as Accepted;setAccepted(body);setJob({jobId:body.jobId,state:body.state as Job['state'],progress:0,attempt:0,createdAt:new Date().toISOString()})}catch(e){setError(e instanceof Error?e.message:'Analysis request failed')}finally{setBusy(false)}};
  useEffect(()=>{
    if(!finding||!token)return;
    let active=true;
    void Promise.all((finding.provenance||[]).filter(p=>p.evidenceId).map(p=>api.evidence(p.evidenceId!,token)))
      .then(refs=>{if(active)setDownloads(refs.filter(r=>r.artifactId).map(r=>({id:r.artifactId!,name:r.kind})))})
      .catch(()=>{if(active)setError('Observation evidence could not be loaded.')});
    return()=>{active=false};
  },[finding,token]);
  const values=finding?.values||{};
  const stats=(values.statistics||{}) as Record<string,unknown>;
  const comparison=(values.comparison||{}) as Record<string,unknown>;
  return <div className="atmosphere-page environmental-workspace">
    <header className="page-heading"><div><div className="eyebrow">Environmental intelligence</div><h1>Atmosphere</h1><p>Explore regional observations of particles in the atmospheric column.</p></div></header>
    <section className="panel" aria-label="Analysis controls"><form onSubmit={submit} className="atmosphere-controls">
      <div><h2>1. Choose an area</h2>{areaError&&<p role="alert">{areaError}</p>}<LocationPicker areas={areas} selectedId={area?.id} loading={loading} token={token} onSelect={a=>{setAreas(old=>[a,...old.filter(x=>x.id!==a.id)]);selectArea(a)}} onDrawing={setDrawing} points={points} onPoints={setPoints}/><SavedAnalyses areaId={area?.id} token={token} domain="atmosphere" onOpen={(_,id)=>{if(token){setAccepted(undefined);setJob(undefined);setDownloads([]);void api.finding(id,token).then(f=>{setFinding(f);setFeatures({type:'FeatureCollection',features:f.geometry?[{type:'Feature',id:f.id,geometry:f.geometry,properties:{domain:'atmosphere'}}]:[]})}).catch(e=>setError(e.message))}}}/>{area&&<small>{area.name}</small>}</div>
      <details className="environment-advanced"><summary>Observation source</summary><div><label htmlFor="atmosphere-product">Product</label><select id="atmosphere-product" value="AEROSOL_OPTICAL_THICKNESS" disabled><option value="AEROSOL_OPTICAL_THICKNESS">TROPOMI aerosol optical thickness · 494 nm</option></select><small>Regional aerosol optical thickness</small></div></details>
      <div><label htmlFor="observation-date">Observation date</label><input id="observation-date" type="date" max={today} value={observationDate} onChange={e=>setObservationDate(e.target.value)}/></div>
      <div><label htmlFor="comparison-date">Earlier comparison date</label><input id="comparison-date" type="date" max={today} value={comparisonDate} onChange={e=>setComparisonDate(e.target.value)}/></div>
      <button className="primary-button" disabled={busy||!token||!area}>{busy?'Submitting…':'Start atmosphere analysis'}</button>
    </form></section>
    <section className="panel"><h2>{area?.name||'Regional map'}</h2><p>Choose an area spanning several regional observation cells.</p><Suspense fallback={<State kind="loading" title="Loading map">Preparing the AOI map.</State>}><AtmosphereMap drawing={drawing} points={points} area={area?.geometry} findings={features} onPoint={point=>setPoints(current=>[...current,point])}/></Suspense></section>
    {error&&<State kind="error" title="Atmosphere request failed">{error}</State>}
    {job&&<section className="panel"><h2>Processing status</h2><p role="status">{job.state} · attempt {job.attempt}</p>{job.state==='FAILED'&&<State kind="error" title="Analysis failed">The processor did not produce a result.</State>}</section>}
    {finding&&<><ReliabilityDetails groups={[{label:"Comparison support",value:comparison.support},{label:"Retrieval uncertainty",value:values.uncertainty}]}/>
    {comparison.trend_claim_permitted===false&&<p>There is not enough shared coverage to describe a reliable regional trend.</p>}
    <section className="metric-grid">
      {([['Mean aerosol thickness',stats.mean,stats.unit],['Median aerosol thickness',stats.median,stats.unit],['Valid grid coverage',typeof stats.coverage_fraction==='number'?(stats.coverage_fraction*100).toFixed(1)+'%':undefined,'5 km aggregation cells'],['Comparable cells',comparison.comparable_cells,'Both dates valid']] as const).map(([label,value,unit])=><article className="metric panel" key={label}><span>{label}</span><strong>{value===undefined?'Unavailable':typeof value==='number'?Number(value).toPrecision(4):String(value)}</strong><small>{typeof unit==='string'?unit:'No valid observation'}</small></article>)}
    </section><section className="panel"><h2>Regional observation map</h2><p>Gray areas are unavailable or quality-masked. Cell values summarize kilometre-scale source pixels.</p></section>
    {downloads.length>0&&token&&<details className="environment-advanced"><summary>Evidence and downloads</summary>{downloads.map(d=><button key={d.id} onClick={()=>void downloadArtifact(d.id,d.name,token).catch(e=>setError(e.message))}>{d.name}</button>)}</details>}
    <section className="panel"><h2>Interpretation</h2><p>AOT is a dimensionless atmospheric aerosol column retrieval. It is not NO₂, SO₂, CO or O₃ concentration, surface PM₂.₅/PM₁₀, AQI, or personal exposure.</p><p>Source: Modified Copernicus Sentinel-5P TROPOMI AER_OT data via S5P-PAL; AOT processor maintained by KNMI. Native source footprints are about 5.6 × 3.6 km; the displayed grid aggregates them into 5 km cells.</p><p>Analysis metadata records observation time, QA availability, precision, valid coverage and uncertainty. Paired-date values are shown as descriptive observations only; a reliable regional trend is withheld when common coverage is insufficient. S5P-PAL displays “all rights reserved”; redistribution terms remain unresolved. Relative hotspots are exploratory and lack independent local accuracy validation.</p></section></>}
    <section className="panel"><h2>Unavailable in this PoC</h2><p>NO₂, SO₂, CO, O₃, aerosol index, CAMS PM₂.₅/PM₁₀, INSAT-3DS fog/smoke, and AQI are unavailable; unavailable data are not displayed as zero.</p></section>
  </div>;
}
