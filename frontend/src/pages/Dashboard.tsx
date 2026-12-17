import {lazy,Suspense,useEffect,useState} from 'react';
import {Link} from 'react-router-dom';
import {LocationPicker} from '../components/LocationPicker';
import {CivicIcon} from '../components/CivicIcon';
import {State} from '../components/States';
import {useWorkspaceArea} from '../hooks/workspaceAreaContext';
import {investigations} from '../layouts/navigation';
import {api} from '../services/api';

const CivicMap=lazy(()=>import('../maps/CivicMap').then(m=>({default:m.CivicMap})));
const initialLayers=Object.fromEntries(investigations.map(item=>[item.path,true]));
export function Dashboard() {
  const {areas,area,token,loading,error:areaError,select}=useWorkspaceArea();
  const [drawing,setDrawing]=useState(false),[points,setPoints]=useState<number[][]>([]);
  const [geo,setGeo]=useState<GeoJSON.FeatureCollection>(),[error,setError]=useState('');
  const [layers,setLayers]=useState<Record<string,boolean>>(initialLayers);
  useEffect(()=>{
    setGeo(undefined);setError('');
    if(!area||!token)return;
    let active=true;
    void api.areaFindings(area.id,token).then(result=>{if(active)setGeo(result);})
      .catch(e=>{if(active)setError(e instanceof Error?e.message:'Findings unavailable.');});
    return()=>{active=false;};
  },[area,token]);
  return <div className="explore-page">
    <header className="page-heading"><div><p className="eyebrow">CivicLens workspace</p>
      <h1>Explore your area</h1><p>Choose a place to view observations and investigate civic questions.</p></div></header>
    <div className="explore-layout">
      <section className="panel map-panel">
        <div className="panel-title"><div><h2>{area?.name||'Area map'}</h2><p className="muted">Select a saved area or draw a new boundary.</p></div></div>
        <LocationPicker areas={areas} selectedId={area?.id} token={token} loading={loading} onSelect={select}
          onDrawing={setDrawing} points={points} onPoints={setPoints}/>
        {(areaError||error)&&<State kind="error" title="Data unavailable">{areaError||error}</State>}
        <Suspense fallback={<State kind="loading" title="Loading map">Preparing the map canvas.</State>}>
          <CivicMap drawing={drawing} points={points} area={area} findings={geo} layers={layers}
            onPoint={p=>setPoints(old=>[...old,p])}/>
        </Suspense>
        <div className="map-legend"><span><i className="legend-area"/>Selected area</span><span><i className="legend-finding"/>Finding location</span></div>
        <details className="layer-controls"><summary>Map layers</summary>
          <div className="layer-row">{investigations.map(item=><label key={item.path}>
            <input type="checkbox" checked={layers[item.path]} onChange={e=>setLayers(old=>({...old,[item.path]:e.target.checked}))}/>{item.label}
          </label>)}</div>
        </details>
      </section>
      <aside className="explore-side">
        <section className="panel"><h2>Recent observations</h2>
          {!area?<State title="Choose an area">Observations appear after you select an authorized area.</State>:
            !geo&&!error?<State kind="loading" title="Loading observations">Checking saved findings.</State>:
            geo?.features.length?<ul className="observation-list">{geo.features.slice(0,6).map((f,i)=>{
              const domain=String(f.properties?.domain||'').toLowerCase();
              const item=investigations.find(x=>x.path===domain);
              return <li key={String(f.id||i)}>{item?<Link to={'/'+item.path}>{item.label}</Link>:<span>{domain||'Finding'}</span>}
                <small>{String(f.properties?.status||'Status unavailable').replaceAll('_',' ')}</small></li>;
            })}</ul>:<State title="No saved observations">Start an investigation to create an authorized finding.</State>}
        </section>
        <section className="panel"><h2>Review workspaces</h2><p className="muted">Open a workspace to inspect authorized observations and reviews.</p>
          <div className="review-links">{investigations.filter(i=>i.group==='Community').map(i=><Link key={i.path} to={'/'+i.path}>{i.label}</Link>)}</div></section>
        <section className="panel"><h2>Ask CivicLens</h2><p>Explore questions using available findings and their sources.</p>
          <Link className="button-primary" to="/intelligence"><CivicIcon name="intelligence"/>Ask a question</Link></section>
      </aside>
    </div>
    <section className="investigation-section"><h2>Investigate a topic</h2>
      {(['Environment','Community'] as const).map(group=><div key={group}><h3>{group}</h3>
        <div className="topic-grid">{investigations.filter(i=>i.group===group).map(i=>
          <Link className="topic-link" to={'/'+i.path} key={i.path}><CivicIcon name={i.icon}/><span>{i.label}</span><CivicIcon name="arrow"/></Link>)}</div>
      </div>)}
    </section>
  </div>;
}
