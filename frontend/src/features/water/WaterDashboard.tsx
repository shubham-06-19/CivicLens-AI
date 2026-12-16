import {ReliabilityDetails} from '../../components/ReliabilityDetails';
import {useCallback,useEffect,useMemo,useState} from 'react';
import {auth,authEnabled} from '../../services/auth';
import {waterApi,type WaterAnalysis} from '../../services/api';
import type {Area} from '../../types/api';
import {AoiSelector} from '../../components/AoiSelector';
import {State} from '../../components/States';
import {WaterMap} from './WaterMap';
import './water.css';

type JsonFeatureCollection=GeoJSON.FeatureCollection;
const number=(value:unknown,digits=0)=>typeof value==='number'&&Number.isFinite(value)?new Intl.NumberFormat('en-IN',{maximumFractionDigits:digits}).format(value):'—';
const artifact=(analysis:WaterAnalysis|undefined,name:string)=>analysis?.artifacts.find(a=>a.name===name);

export function WaterDashboard(){
 const [token,setToken]=useState<string>(),[areas,setAreas]=useState<Area[]>([]),[areaId,setAreaId]=useState(''),[analysis,setAnalysis]=useState<WaterAnalysis>(),[water,setWater]=useState<JsonFeatureCollection>(),[nonwater,setNonwater]=useState<JsonFeatureCollection>(),[unknown,setUnknown]=useState<JsonFeatureCollection>(),[stableWater,setStableWater]=useState<JsonFeatureCollection>(),[stableNonwater,setStableNonwater]=useState<JsonFeatureCollection>(),[changeUnknown,setChangeUnknown]=useState<JsonFeatureCollection>(),[expansion,setExpansion]=useState<JsonFeatureCollection>(),[depletion,setDepletion]=useState<JsonFeatureCollection>(),[preview,setPreview]=useState(''),[busy,setBusy]=useState(false),[error,setError]=useState(''),[drawing,setDrawing]=useState(false),[points,setPoints]=useState<number[][]>([]);
 const [startDate,setStartDate]=useState('2025-03-12'),[endDate,setEndDate]=useState('2025-03-22'),[threshold,setThreshold]=useState('0'),[cloud,setCloud]=useState('20');
 useEffect(()=>{void auth?.getUser().then(user=>setToken(user&&!user.expired?user.access_token:undefined))},[]);
 const loadAreas=useCallback(async(accessToken:string)=>{try{const result=await waterApi.areas(accessToken);setAreas(result);if(!areaId&&result.length)setAreaId(result[0].id)}catch(e){setError(e instanceof Error?e.message:'Unable to load areas')}},[areaId]);
 useEffect(()=>{if(token)void loadAreas(token)},[token,loadAreas]);
 const jobId=analysis?.jobId,state=analysis?.state,hasSummary=Boolean(analysis?.summary);
 useEffect(()=>{if(!token||!jobId||!state)return;const projectionPending=state==='SUCCEEDED'&&!hasSummary;const stillRunning=['QUEUED','RUNNING','RETRY_WAIT','CANCEL_REQUESTED'].includes(state);if(!projectionPending&&!stillRunning)return;const poll=async()=>{try{const next=await waterApi.analysis(jobId,token);setAnalysis(next)}catch(e){setError(e instanceof Error?e.message:'Unable to refresh Water analysis')}};const timer=window.setInterval(()=>void poll(),2000);return()=>window.clearInterval(timer)},[jobId,state,hasSummary,token]);
 useEffect(()=>{if(!token||!analysis||analysis.state!=='SUCCEEDED')return;let alive=true,previewUrl='';const load=async(name:string,set:(fc:JsonFeatureCollection|undefined)=>void)=>{const ref=artifact(analysis,name);if(!ref){set(undefined);return}try{const blob=await waterApi.artifact(ref.id,token);const parsed=JSON.parse(await blob.text()) as JsonFeatureCollection;if(alive)set(parsed)}catch{if(alive)set(undefined)}};void load('water-extent.geojson',setWater);void load('water-nonwater.geojson',setNonwater);void load('water-unknown.geojson',setUnknown);void load('water-stable.geojson',setStableWater);void load('water-stable-nonwater.geojson',setStableNonwater);void load('water-change-unknown.geojson',setChangeUnknown);void load('water-expansion.geojson',setExpansion);void load('water-depletion.geojson',setDepletion);const previewArtifact=artifact(analysis,'water-preview.png');if(previewArtifact)void waterApi.artifact(previewArtifact.id,token).then(blob=>{previewUrl=URL.createObjectURL(blob);if(alive)setPreview(previewUrl)}).catch(()=>{});return()=>{alive=false;if(previewUrl)URL.revokeObjectURL(previewUrl)}},[analysis,token]);
 const summary=analysis?.summary as Record<string,unknown>|null|undefined,comparison=analysis?.comparison as Record<string,unknown>|null|undefined;
 const sensitivity=summary?.threshold_sensitivity as Record<string,{water_area_m2?:number}>|undefined;
 const accepted=useMemo(()=>analysis?.state==='SUCCEEDED',[analysis?.state]);
 async function submit(){if(!token||!areaId){setError('Sign in and select an area before submitting.');return}setBusy(true);setError('');try{const queued=await waterApi.submit({areaId,startDate,endDate,threshold:Number(threshold),maxCloudCover:Number(cloud)},token);setWater(undefined);setExpansion(undefined);setDepletion(undefined);setAnalysis(await waterApi.analysis(queued.jobId,token))}catch(e){setError(e instanceof Error?e.message:'Unable to submit Water analysis')}finally{setBusy(false)}}
 function saved(area:Area){setAreas(existing=>[area,...existing.filter(item=>item.id!==area.id)]);setAreaId(area.id)}
 return <div className="water-page">
  <header className="water-heading"><div><div className="eyebrow">SATELLITE OBSERVATION · EXPLORATORY</div><h1>Water intelligence</h1><p>Observed surface-water extent and change from quality-masked Sentinel-2 imagery.</p></div><span className="water-status">{analysis?.state||'READY'}</span></header>
  {authEnabled&&!token&&<State kind="error" title="Authentication required">Sign in to manage areas and submit authorized analysis.</State>}
  {error&&<State kind="error" title="Water request failed">{error}</State>}
  <div className="water-grid">
   <section className="panel water-controls"><div className="panel-title"><div><span className="eyebrow">ANALYSIS INPUTS</span><h2>Observation window</h2></div></div>
    <label>Area of interest<select value={areaId} onChange={e=>setAreaId(e.target.value)}><option value="">Select an area</option>{areas.map(area=><option key={area.id} value={area.id}>{area.name}</option>)}</select></label>
    <div className="water-date-grid"><label>From<input type="date" value={startDate} onChange={e=>setStartDate(e.target.value)}/></label><label>To<input type="date" value={endDate} onChange={e=>setEndDate(e.target.value)}/></label></div>
    <div className="water-date-grid"><label>NDWI threshold<input type="number" min="-1" max="1" step="0.1" value={threshold} onChange={e=>setThreshold(e.target.value)}/></label><label>Max cloud %<input type="number" min="0" max="100" value={cloud} onChange={e=>setCloud(e.target.value)}/></label></div>
    <button className="chip water-run" disabled={busy||!token||!areaId} onClick={()=>void submit()}>{busy?'Submitting…':'Run satellite analysis'}</button>
    {analysis&&<p className="muted">Job {analysis.jobId} · {analysis.startDate} to {analysis.endDate} · threshold {analysis.threshold}</p>}
    <AoiSelector token={token} onSaved={saved} drawing={drawing} onDrawing={setDrawing} points={points} onPoints={setPoints}/>
    {analysis&&!['SUCCEEDED','FAILED','CANCELLED'].includes(analysis.state)&&<progress max="100" value={analysis.state==='RUNNING'?50:8}/>}
   </section>
   <section className="panel water-map-panel"><div className="panel-title"><div><span className="eyebrow">GEOSPATIAL RESULTS</span><h2>Observed extent and change</h2></div><div className="water-legend"><span><i className="legend-nonwater"/>Non-water</span><span><i className="legend-water"/>Water</span><span><i className="legend-stable"/>Stable water</span><span><i className="legend-unknown"/>Unknown</span><span><i className="legend-expand"/>Expansion</span><span><i className="legend-deplete"/>Depletion</span></div></div><WaterMap water={water} nonwater={nonwater} unknown={unknown} stableWater={stableWater} stableNonwater={stableNonwater} changeUnknown={changeUnknown} expansion={expansion} depletion={depletion}/><p className="muted">Unknown pixels are invalid, quality-masked, or outside the AOI. Change is computed only where both dates are valid.</p></section>
  </div>
  {analysis?.state==='FAILED'&&<State kind="error" title="Analysis failed">The processing job failed. Check the job record for its safe error code.</State>}
  {accepted&&summary&&<>
   <ReliabilityDetails groups={[{label:"Reflectance and coverage",value:summary.reflectance_diagnostics}]}/>
   <section className="water-metrics">{[['Detected water area',`${number(summary.water_area_m2)} m²`],['Water pixels',number(summary.water_pixels)],['Valid observations',`${number(summary.valid_coverage_percent,2)}%`],['NDWI threshold',String(summary.threshold??'—')]].map(([label,value])=><article key={label} className="panel water-metric"><span>{label}</span><strong>{value}</strong><small>Exploratory observation</small></article>)}</section>
   {typeof summary.ndwi_out_of_range_pixels==='number'&&summary.ndwi_out_of_range_pixels>0&&<p className="water-caveat">{number(summary.ndwi_out_of_range_pixels)} valid pixels have finite NDWI outside [-1, 1] after the product scale/offset conversion. Review the recorded reflectance diagnostics and validity policy before interpretation.</p>}
   <div className="water-grid water-lower"><section className="panel"><div className="panel-title"><h2>Threshold sensitivity</h2></div><p className="muted">Observed area changes as the NDWI cutoff changes; no universal validated cutoff is asserted.</p><table className="water-table"><thead><tr><th>Threshold</th><th>Water area</th></tr></thead><tbody>{Object.entries(sensitivity||{}).map(([cutoff,value])=><tr key={cutoff}><td>{cutoff}</td><td>{number(value.water_area_m2)} m²</td></tr>)}</tbody></table></section>
    <section className="panel"><div className="panel-title"><h2>Historical comparison</h2></div>{comparison?<><p>{String((comparison.observation_a as Record<string,unknown>)?.datetime||'Earlier')} → {String((comparison.observation_b as Record<string,unknown>)?.datetime||'Later')}</p><div className="comparison-stats"><span>Comparable coverage<strong>{number(comparison.common_valid_coverage_percent,2)}%</strong></span><span>Net area change<strong>{number(comparison.net_change_m2)} m²</strong></span><span>Expansion<strong>{number(comparison.expansion_area_m2)} m²</strong></span><span>Depletion<strong>{number(comparison.depletion_area_m2)} m²</strong></span></div></>:<p className="muted">A single qualifying scene was found. Extend the date range to compare observations.</p>}<p className="water-caveat">Exploratory NDWI; no independent accuracy validation or validated lake boundary. Area is not water volume or water quality.</p></section></div>
   {preview&&<figure className="water-preview"><img src={preview} alt="Water, non-water, and unknown observation preview"/><figcaption>Raster preview from the latest observation; classes are exploratory.</figcaption></figure>}
  </>}
 </div>;
}
