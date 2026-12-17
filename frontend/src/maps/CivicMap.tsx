import {useEffect,useRef,useState} from 'react';
import maplibregl, {type Map as MLMap} from 'maplibre-gl';
import 'maplibre-gl/dist/maplibre-gl.css';
import type {Area} from '../types/api';

type Props={drawing:boolean;points:number[][];findings?:GeoJSON.FeatureCollection;layers:Record<string,boolean>;
  onPoint:(point:number[])=>void;area?:Area};
/** Geographic graticule for offline navigation. No external map requests are made. */
function gridFor(map:MLMap):GeoJSON.FeatureCollection {
  const bounds=map.getBounds(), west=Math.max(-180,bounds.getWest()), east=Math.min(180,bounds.getEast());
  const south=Math.max(-85,bounds.getSouth()), north=Math.min(85,bounds.getNorth());
  const target=360/Math.pow(2,map.getZoom()+2);
  const step=[.0001,.0005,.001,.005,.01,.05,.1,.5,1,5,10,30,60].find(v=>v>=target)??60;
  const features:GeoJSON.Feature[]=[];
  for(let x=Math.ceil(west/step)*step;x<=east&&features.length<160;x+=step)
    features.push({type:'Feature',properties:{},geometry:{type:'LineString',coordinates:[[x,south],[x,north]]}});
  for(let y=Math.ceil(south/step)*step;y<=north&&features.length<320;y+=step)
    features.push({type:'Feature',properties:{},geometry:{type:'LineString',coordinates:[[west,y],[east,y]]}});
  return {type:'FeatureCollection',features};
}
/** Local coordinate canvas. No external tiles or location data are transmitted. */
export function CivicMap({drawing,points,findings,layers,onPoint,area}:Props) {
  const host=useRef<HTMLDivElement>(null), mapRef=useRef<MLMap|null>(null);
  const interaction=useRef({drawing,onPoint}), [ready,setReady]=useState(false),[failed,setFailed]=useState(false);
  useEffect(()=>{interaction.current={drawing,onPoint};},[drawing,onPoint]);
  useEffect(()=>{
    if(!host.current)return;
    let map:MLMap;
    try {
      map=new maplibregl.Map({container:host.current,style:{version:8,sources:{},layers:[{id:'background',type:'background',paint:{'background-color':'#e4edf0'}}]},
        center:[72.91,19.125],zoom:12,attributionControl:false});
      mapRef.current=map;
      map.addControl(new maplibregl.NavigationControl({showCompass:true}),'top-right');
      map.on('click',e=>{if(interaction.current.drawing)interaction.current.onPoint([e.lngLat.lng,e.lngLat.lat]);});
      map.on('load',()=>{
        const empty:GeoJSON.FeatureCollection={type:'FeatureCollection',features:[]};
        map.addSource('grid',{type:'geojson',data:gridFor(map)});
        map.addLayer({id:'coordinate-grid',type:'line',source:'grid',paint:{'line-color':'#b9cbd2','line-width':1,'line-opacity':.7}});
        map.on('moveend',()=>{(map.getSource('grid') as maplibregl.GeoJSONSource).setData(gridFor(map));});
        map.addSource('aoi',{type:'geojson',data:empty});
        map.addLayer({id:'aoi-fill',type:'fill',source:'aoi',paint:{'fill-color':'#006d68','fill-opacity':.19}});
        map.addLayer({id:'aoi-line',type:'line',source:'aoi',paint:{'line-color':'#006d68','line-width':2}});
        map.addLayer({id:'aoi-points',type:'circle',source:'aoi',filter:['==',['geometry-type'],'Point'],paint:{'circle-radius':5,'circle-color':'#006d68'}});
        map.addSource('findings',{type:'geojson',data:empty});
        map.addLayer({id:'finding-fill',type:'fill',source:'findings',paint:{'fill-color':'#3774a0','fill-opacity':.25}});
        map.addLayer({id:'finding-points',type:'circle',source:'findings',paint:{'circle-radius':6,'circle-color':'#3774a0','circle-stroke-color':'white','circle-stroke-width':2}});
        setReady(true);
      });
    } catch {setFailed(true);return;}
    return ()=>{map.remove();mapRef.current=null;};
  },[]);
  useEffect(()=>{
    const map=mapRef.current;if(!ready||!map)return;
    const features:GeoJSON.Feature[]=[];
    if(area)features.push({type:'Feature',properties:{},geometry:area.geometry});
    if(drawing&&points.length>=3)features.push({type:'Feature',properties:{},geometry:{type:'Polygon',coordinates:[[...points,points[0]]]}});
    if(drawing)points.forEach(p=>features.push({type:'Feature',properties:{},geometry:{type:'Point',coordinates:p}}));
    (map.getSource('aoi') as maplibregl.GeoJSONSource).setData({type:'FeatureCollection',features});
  },[ready,area,drawing,points]);
  useEffect(()=>{
    const map=mapRef.current;if(!ready||!map||!area)return;
    const bounds=new maplibregl.LngLatBounds();
    const visit=(coordinates:unknown):void=>{if(!Array.isArray(coordinates))return;
      if(typeof coordinates[0]==='number'&&typeof coordinates[1]==='number')bounds.extend([coordinates[0],coordinates[1]]);
      else coordinates.forEach(visit);};
    visit(area.geometry.coordinates);if(!bounds.isEmpty())map.fitBounds(bounds,{padding:45,maxZoom:15,duration:0});
  },[ready,area]);
  useEffect(()=>{
    const map=mapRef.current;if(!ready||!map)return;
    const visible=(findings?.features||[]).filter(f=>layers[String(f.properties?.domain).toLowerCase()]!==false&&f.geometry);
    (map.getSource('findings') as maplibregl.GeoJSONSource).setData({type:'FeatureCollection',features:visible});
  },[ready,findings,layers]);
  return <div className="map-wrap"><div ref={host} className={`map ${drawing?'map-drawing':''}`} aria-label="Interactive area and findings map"/>
    <div className="map-note" role="status">{failed?'Map unavailable. Use coordinate entry to select an area.':
      drawing?'Select boundary points on the map.':'Coordinate canvas · No basemap configured'}</div></div>;
}
