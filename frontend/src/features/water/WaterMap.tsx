import {useEffect,useRef,useState} from 'react';
import maplibregl from 'maplibre-gl';
import 'maplibre-gl/dist/maplibre-gl.css';
type Props={water?:GeoJSON.FeatureCollection;nonwater?:GeoJSON.FeatureCollection;unknown?:GeoJSON.FeatureCollection;stableWater?:GeoJSON.FeatureCollection;stableNonwater?:GeoJSON.FeatureCollection;changeUnknown?:GeoJSON.FeatureCollection;expansion?:GeoJSON.FeatureCollection;depletion?:GeoJSON.FeatureCollection;drawing?:boolean;points?:number[][];area?:GeoJSON.Polygon|GeoJSON.MultiPolygon;onPoint?:(point:number[])=>void};
const empty:GeoJSON.FeatureCollection={type:'FeatureCollection',features:[]};
const colors={nonwater:'#8d7f5b','stable-nonwater':'#746746',unknown:'#8f9499',water:'#1676d2','stable-water':'#67b5e8','change-unknown':'#aeb4ba',expansion:'#36b46a',depletion:'#d74843'};
export function WaterMap({water,nonwater,unknown,stableWater,stableNonwater,changeUnknown,expansion,depletion,drawing=false,points,area,onPoint}:Props){
 const host=useRef<HTMLDivElement>(null),map=useRef<maplibregl.Map|null>(null),interaction=useRef({drawing,onPoint});
 const [loaded,setLoaded]=useState(false);
 useEffect(()=>{interaction.current={drawing,onPoint}},[drawing,onPoint]);
 useEffect(()=>{
  if(!host.current)return;
  const instance=new maplibregl.Map({container:host.current,style:{version:8,sources:{},layers:[{id:'background',type:'background',paint:{'background-color':'#e8eef0'}}]},center:[72.91,19.125],zoom:12,attributionControl:false});
  map.current=instance;instance.addControl(new maplibregl.NavigationControl({showCompass:false}),'top-right');
  instance.on('click',e=>{if(interaction.current.drawing)interaction.current.onPoint?.([e.lngLat.lng,e.lngLat.lat])});
  instance.on('load',()=>{
   for(const [name,color] of Object.entries(colors)){
    instance.addSource(name,{type:'geojson',data:empty});
    instance.addLayer({id:name+'-fill',type:'fill',source:name,paint:{'fill-color':color,'fill-opacity':.7}});
    instance.addLayer({id:name+'-line',type:'line',source:name,paint:{'line-color':color,'line-width':1}});
   }
   instance.addSource('selection',{type:'geojson',data:empty});
   instance.addLayer({id:'selection-line',type:'line',source:'selection',paint:{'line-color':'#006d68','line-width':3}});
   setLoaded(true);
  });
  return()=>{instance.remove();map.current=null};
 },[]);
 useEffect(()=>{
  const m=map.current;if(!loaded||!m)return;
  const data={'water':water,nonwater,unknown,'stable-water':stableWater,'stable-nonwater':stableNonwater,'change-unknown':changeUnknown,expansion,depletion};
  for(const [name,value] of Object.entries(data))(m.getSource(name) as maplibregl.GeoJSONSource)?.setData(value||empty);
 },[loaded,water,nonwater,unknown,stableWater,stableNonwater,changeUnknown,expansion,depletion]);
 useEffect(()=>{
  const m=map.current;if(!loaded||!m)return;
  const geometry:GeoJSON.Geometry|undefined=drawing&&points&&points.length>=3?{type:'Polygon',coordinates:[[...points,points[0]]]}:area;
  (m.getSource('selection') as maplibregl.GeoJSONSource)?.setData(geometry?{type:'Feature',properties:{},geometry}:empty);
 },[loaded,drawing,points,area]);
 useEffect(()=>{
  const m=map.current;if(!loaded||!m||!area)return;
  const bounds=new maplibregl.LngLatBounds();
  const visit=(v:unknown):void=>{if(Array.isArray(v)){if(typeof v[0]==='number'&&typeof v[1]==='number')bounds.extend([v[0],v[1]]);else v.forEach(visit)}};
  visit(area.coordinates);if(!bounds.isEmpty())m.fitBounds(bounds,{padding:35,maxZoom:15,duration:0});
 },[loaded,area]);
 return <div className="water-map-wrap"><div className={'water-map'+(drawing?' map-drawing':'')} ref={host} aria-label="Water extent and historical change map"/><p className="environment-map-note">{drawing?'Click at least three points to outline the area.':'Coordinate canvas without a basemap. Select a layer to inspect the result.'}</p></div>;
}
