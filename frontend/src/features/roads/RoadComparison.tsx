import {useEffect,useState} from 'react';
import type {RoadAnalysis,RoadObservation} from './roadTypes';

const base=(import.meta.env.VITE_API_BASE_URL||'').replace(/\/$/,'');
function ObservationImage({item,token}:{item:RoadObservation;token:string}){
 const [url,setUrl]=useState(''),[error,setError]=useState(false);
 useEffect(()=>{let active=true,objectUrl='';setUrl('');setError(false);
  void fetch(`${base}/api/v1/artifacts/${encodeURIComponent(item.artifactId)}/content`,{headers:{Authorization:'Bearer '+token}})
   .then(r=>{if(!r.ok)throw new Error();return r.blob()}).then(blob=>{objectUrl=URL.createObjectURL(blob);if(active)setUrl(objectUrl);else URL.revokeObjectURL(objectUrl)})
   .catch(()=>{if(active)setError(true)});return()=>{active=false;if(objectUrl)URL.revokeObjectURL(objectUrl)};
 },[item.artifactId,token]);
 return <figure>{url&&<img src={url} alt={'Mapillary observation '+item.observation.image_id}/>} {error&&<p>Image unavailable</p>}
  <figcaption>{item.observation.captured_at.slice(0,10)} · <a href={item.observation.source_url} target="_blank" rel="noreferrer">{item.observation.attribution}</a></figcaption></figure>;
}
export function RoadComparison({analysis,token}:{analysis:RoadAnalysis;token:string}){
 const pairs=analysis.summary?.summary.historical_comparison_candidates||[];
 const [selected,setSelected]=useState(0);const pair=pairs[selected];
 const images=pair?.image_ids.map(id=>analysis.observations.find(o=>o.observation.image_id===id)).filter((x):x is RoadObservation=>!!x)||[];
 return <section className="panel"><h2>Historical image review</h2>
  {!pairs.length?<p>No pair has the required date, location and viewing direction metadata for comparison.</p>:<>
   <p>These nearby views are candidates for manual comparison. Confirm the same road surface and viewpoint before interpreting any change.</p>
   <label>Pair<select value={selected} onChange={e=>setSelected(Number(e.target.value))}>{pairs.map((p,i)=><option key={i} value={i}>{p.image_ids.join(' / ')} · {p.days_apart} days apart</option>)}</select></label>
   <div className="roads-comparison">{images.map(item=><ObservationImage key={item.findingId} item={item} token={token}/>)}</div>
  </>}
 </section>;
}
