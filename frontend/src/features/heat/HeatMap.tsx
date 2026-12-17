import {useEffect,useRef,useState} from 'react';
import maplibregl from 'maplibre-gl';
import 'maplibre-gl/dist/maplibre-gl.css';

export type HeatLayer='temperature-overlay.png'|'ndvi-overlay.png'|'hotspot-overlay.png'|'hot-low-vegetation-overlay.png';
type Props={bbox?:number[];url?:string;layer:HeatLayer;drawing?:boolean;points?:number[][];area?:GeoJSON.Polygon|GeoJSON.MultiPolygon;onPoint?:(point:number[])=>void};
export function HeatMap({bbox,url,layer,drawing=false,points,area,onPoint}:Props){
 const host=useRef<HTMLDivElement>(null),map=useRef<maplibregl.Map|null>(null),interaction=useRef({drawing,onPoint});
 const [loaded,setLoaded]=useState(false);
 useEffect(()=>{interaction.current={drawing,onPoint}},[drawing,onPoint]);
 useEffect(()=>{
  if(!host.current)return;
  const m=new maplibregl.Map({container:host.current,style:{version:8,sources:{},layers:[{id:'background',type:'background',paint:{'background-color':'#e8eef0'}}]},center:[72.91,19.1275],zoom:12,attributionControl:false});
  map.current=m;m.addControl(new maplibregl.NavigationControl({showCompass:false}),'top-right');
  m.on('click',e=>{if(interaction.current.drawing)interaction.current.onPoint?.([e.lngLat.lng,e.lngLat.lat])});
  m.on('load',()=>{
   m.addSource('selection',{type:'geojson',data:{type:'FeatureCollection',features:[]}});
   m.addLayer({id:'selection-line',type:'line',source:'selection',paint:{'line-color':'#006d68','line-width':3}});
   setLoaded(true);
  });
  return()=>{m.remove();map.current=null};
 },[]);
 useEffect(()=>{
  const m=map.current;if(!m||!loaded)return;
  const geometry=drawing&&points&&points.length>=3?{type:'Polygon' as const,coordinates:[[...points,points[0]]]}:area;
  (m.getSource('selection') as maplibregl.GeoJSONSource).setData(geometry?{type:'Feature',properties:{},geometry}:{type:'FeatureCollection',features:[]});
 },[loaded,drawing,points,area]);
 useEffect(()=>{
  const m=map.current;if(!m||!loaded||!area)return;
  const bounds=new maplibregl.LngLatBounds();
  const visit=(v:unknown):void=>{if(Array.isArray(v)){if(typeof v[0]==='number'&&typeof v[1]==='number')bounds.extend([v[0],v[1]]);else v.forEach(visit)}};
  visit(area.coordinates);if(!bounds.isEmpty())m.fitBounds(bounds,{padding:35,maxZoom:15,duration:0});
 },[loaded,area]);
 useEffect(()=>{
  const m=map.current;if(!m||!loaded)return;
  if(!url||!bbox||bbox.length!==4){
   if(m.getLayer('heat-overlay-layer'))m.removeLayer('heat-overlay-layer');
   if(m.getSource('heat-overlay'))m.removeSource('heat-overlay');
   return;
  }
  const [west,south,east,north]=bbox;
  const coordinates:[[number,number],[number,number],[number,number],[number,number]]=[[west,north],[east,north],[east,south],[west,south]];
  const source=m.getSource('heat-overlay') as maplibregl.ImageSource|undefined;
  if(source)source.updateImage({url,coordinates});
  else {m.addSource('heat-overlay',{type:'image',url,coordinates});m.addLayer({id:'heat-overlay-layer',type:'raster',source:'heat-overlay',paint:{'raster-opacity':.85}},'selection-line')}
  m.setPaintProperty('heat-overlay-layer','raster-opacity',layer.includes('hot')?.92:.85);
 },[loaded,url,layer,bbox]);
 return <div className="map-wrap"><div ref={host} className={'map'+(drawing?' map-drawing':'')} aria-label="Interactive surface temperature map"/><div className="map-note">{drawing?'Click at least three points to outline an area':url?'Observation overlay · coordinate canvas':'Select an area or run an analysis'}</div></div>
}
