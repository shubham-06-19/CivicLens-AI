import {useEffect,useRef} from 'react';
import maplibregl,{type Map as MLMap} from 'maplibre-gl';
import 'maplibre-gl/dist/maplibre-gl.css';
import type {Area,Observation} from './sanitationApi';
type Props={area?:Area;items:Observation[];selected?:string;onSelect:(id:string)=>void;onPoint?:(p:number[])=>void;drawing?:boolean;points?:number[][]};
export function SanitationMap(props:Props){
 const host=useRef<HTMLDivElement>(null),map=useRef<MLMap|null>(null),latest=useRef(props);latest.current=props;
 const refresh=()=>{const m=map.current;if(!m?.getSource('observations'))return;const p=latest.current;
  (m.getSource('observations') as maplibregl.GeoJSONSource).setData({type:'FeatureCollection',features:p.items.map(o=>({type:'Feature',properties:{id:o.id,selected:o.id===p.selected},geometry:{type:'Point',coordinates:[o.longitude,o.latitude]}}))});
  const geom=p.drawing?(p.points&&p.points.length>=3?{type:'Polygon' as const,coordinates:[[...p.points,p.points[0]]]}:undefined):p.area?.geometry;
  (m.getSource('area') as maplibregl.GeoJSONSource).setData(geom?{type:'Feature',properties:{},geometry:geom}:{type:'FeatureCollection',features:[]});
 };
 useEffect(()=>{if(!host.current)return;const m=new maplibregl.Map({container:host.current,center:[72.91,19.125],zoom:12,style:{version:8,sources:{},layers:[{id:'background',type:'background',paint:{'background-color':'#e8eef0'}}]}});map.current=m;
  m.addControl(new maplibregl.NavigationControl({showCompass:false}),'top-right');
  m.on('load',()=>{m.addSource('area',{type:'geojson',data:{type:'FeatureCollection',features:[]}});m.addLayer({id:'area-fill',type:'fill',source:'area',paint:{'fill-color':'#228b72','fill-opacity':.16}});
   m.addSource('observations',{type:'geojson',data:{type:'FeatureCollection',features:[]}});m.addLayer({id:'points',type:'circle',source:'observations',paint:{'circle-radius':7,'circle-color':['case',['get','selected'],'#e77c24','#2675c7'],'circle-stroke-color':'#fff','circle-stroke-width':2}});refresh()});
  m.on('click',e=>{if(latest.current.drawing){latest.current.onPoint?.([e.lngLat.lng,e.lngLat.lat]);return}if(!m.getLayer('points'))return;const hit=m.queryRenderedFeatures(e.point,{layers:['points']})[0];if(hit?.properties?.id)latest.current.onSelect(String(hit.properties.id))});
  return()=>{m.remove();map.current=null};
 },[]);
 useEffect(()=>{if(!props.area||!map.current)return;const g=props.area.geometry;
  const polygons=g.type==='Polygon'?[g.coordinates]:g.coordinates;const points=polygons.flat(2);
  if(points.length){const bounds=new maplibregl.LngLatBounds();for(const p of points)bounds.extend([p[0],p[1]]);map.current.fitBounds(bounds,{padding:30,maxZoom:15,duration:0})}
 },[props.area]);
 useEffect(refresh,[props.area,props.items,props.selected,props.drawing,props.points]);
 return <div className="map-wrap"><div className="sanitation-map" ref={host} aria-label="Sanitation observation locations"/><p className="map-note">Coordinate canvas · No basemap configured</p></div>;
}
