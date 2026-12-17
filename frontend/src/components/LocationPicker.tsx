import {useState} from 'react';
import type {Area} from '../types/api';
import {api} from '../services/api';
import {validPolygon} from '../utils/geometry';

export interface LocationPickerProps {
  areas: Area[]; selectedId?: string; token?: string; loading?: boolean;
  onSelect: (area: Area) => void; onDrawing: (drawing: boolean) => void;
  points: number[][]; onPoints: (points: number[][]) => void;
}

/** Controlled location selection. The parent renders the map and supplies authorized areas. */
export function LocationPicker({areas,selectedId,token,loading,onSelect,onDrawing,points,onPoints}: LocationPickerProps) {
  const [drawing,setDrawing]=useState(false), [name,setName]=useState(''), [error,setError]=useState('');
  const [lon,setLon]=useState(''), [lat,setLat]=useState(''), [saving,setSaving]=useState(false);
  function close() {setDrawing(false);onDrawing(false);onPoints([]);setError('');}
  function addCoordinate() {
    const x=Number(lon), y=Number(lat);
    if(!lon.trim()||!lat.trim()||!Number.isFinite(x)||!Number.isFinite(y)||Math.abs(x)>180||Math.abs(y)>90) {
      setError('Enter longitude between −180 and 180 and latitude between −90 and 90.'); return;
    }
    onPoints([...points,[x,y]]);setLon('');setLat('');setError('');
  }
  async function save() {
    if(!token) {setError('Sign in to save an area.');return;}
    if(!name.trim()||!validPolygon(points)) {setError('Name the area and select at least three valid boundary points.');return;}
    setSaving(true);setError('');
    try {
      const area=await api.createArea({name:name.trim(),geometry:{type:'Polygon',coordinates:[[...points,points[0]]]}},token);
      onSelect(area);setName('');close();
    } catch(e) {setError(e instanceof Error?e.message:'Could not save the area.');}
    finally {setSaving(false);}
  }
  return <div className="location-picker">
    <label>Saved area
      <select value={selectedId||''} disabled={!token||loading} onChange={e=>{const area=areas.find(a=>a.id===e.target.value);if(area){close();onSelect(area);}}}>
        <option value="">{loading?'Loading areas…':'Choose an area'}</option>
        {areas.map(a=><option key={a.id} value={a.id}>{a.name}</option>)}
      </select>
    </label>
    {!drawing?<button className="secondary-button" type="button" disabled={!token} onClick={()=>{setDrawing(true);onDrawing(true);onPoints([]);setError('');}}>Draw new area</button>:
      <div className="draw-controls">
        <p>Select boundary points on the map. Add at least three.</p>
        <label>Area name<input value={name} maxLength={160} onChange={e=>setName(e.target.value)}/></label>
        <div className="button-row"><button type="button" onClick={()=>onPoints(points.slice(0,-1))} disabled={!points.length}>Undo point</button>
          <button type="button" onClick={()=>onPoints([])} disabled={!points.length}>Clear</button><span role="status">{points.length} points</span></div>
        <details><summary>Enter coordinates instead</summary>
          <div className="coordinate-inputs"><label>Longitude<input type="number" step="any" value={lon} onChange={e=>setLon(e.target.value)}/></label>
            <label>Latitude<input type="number" step="any" value={lat} onChange={e=>setLat(e.target.value)}/></label></div>
          <button type="button" onClick={addCoordinate}>Add point</button>
        </details>
        <div className="button-row"><button className="button-primary" type="button" disabled={saving} onClick={()=>void save()}>{saving?'Saving…':'Save area'}</button>
          <button type="button" onClick={close}>Cancel</button></div>
      </div>}
    {!token&&<p className="muted">Sign in to select or save an area.</p>}
    {error&&<p role="alert" className="error-text">{error}</p>}
  </div>;
}
