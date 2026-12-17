import {useEffect,useRef} from 'react';
import maplibregl,{type Map as MLMap} from 'maplibre-gl';
import 'maplibre-gl/dist/maplibre-gl.css';
import type {RoadObservation} from './roadTypes';

type Props={observations:RoadObservation[];selected?:string;area?:GeoJSON.Polygon|GeoJSON.MultiPolygon;
 drawing:boolean;points:number[][];onPoint:(p:number[])=>void;onSelect:(id:string)=>void};
export function RoadMap(props:Props){
 const host=useRef<HTMLDivElement>(null),map=useRef<MLMap|null>(null),latest=useRef(props);latest.current=props;
 const refresh=()=>{const m=map.current;if(!m?.isStyleLoaded()||!m.getSource('road-images'))return;
  const p=latest.current;const features:GeoJSON.Feature[]=p.observations.map(o=>({type:'Feature',id:o.findingId,properties:{id:o.findingId,selected:o.findingId===p.selected},geometry:{type:'Point',coordinates:[o.observation.longitude,o.observation.latitude]}}));
  (m.getSource('road-images') as maplibregl.GeoJSONSource).setData({type:'FeatureCollection',features});
  const drawn=p.points.length>=3?{type:'Polygon' as const,coordinates:[[...p.points,p.points[0]]]}:undefined;
  const polygon=p.drawing?drawn:p.area;
  (m.getSource('road-area') as maplibregl.GeoJSONSource).setData(polygon?{type:'Feature',properties:{},geometry:polygon}:{type:'FeatureCollection',features:[]});
 };
 useEffect(()=>{if(!host.current)return;const m=new maplibregl.Map({container:host.current,center:[72.91,19.125],zoom:12,
  style:{version:8,sources:{},layers:[{id:'background',type:'background',paint:{'background-color':'#e8eef0'}}]}});map.current=m;
  m.addControl(new maplibregl.NavigationControl({showCompass:false}),'top-right');m.on('load',()=>{
   m.addSource('road-area',{type:'geojson',data:{type:'FeatureCollection',features:[]}});
   m.addLayer({id:'road-area-fill',type:'fill',source:'road-area',paint:{'fill-color':'#22a99a','fill-opacity':.17}});
   m.addLayer({id:'road-area-line',type:'line',source:'road-area',paint:{'line-color':'#168879','line-width':2}});
   m.addSource('road-images',{type:'geojson',data:{type:'FeatureCollection',features:[]}});
   m.addLayer({id:'road-points',type:'circle',source:'road-images',paint:{'circle-radius':['case',['get','selected'],9,6],'circle-color':['case',['get','selected'],'#e77c24','#2675c7'],'circle-stroke-width':2,'circle-stroke-color':'#fff'}});refresh();
  });m.on('click',e=>{if(latest.current.drawing){latest.current.onPoint([e.lngLat.lng,e.lngLat.lat]);return;}
   if(!m.getLayer('road-points'))return;const hit=m.queryRenderedFeatures(e.point,{layers:['road-points']})[0];if(hit?.properties?.id)latest.current.onSelect(String(hit.properties.id));});
  return()=>{m.remove();map.current=null};},[]);
 useEffect(()=>{if(!props.area||!map.current)return;const polygons=props.area.type==='Polygon'?[props.area.coordinates]:props.area.coordinates;const points=polygons.flat(2);if(points.length){const bounds=new maplibregl.LngLatBounds();for(const p of points)bounds.extend([p[0],p[1]]);map.current.fitBounds(bounds,{padding:32,maxZoom:15,duration:0})}},[props.area]);
 useEffect(refresh,[props.observations,props.selected,props.area,props.points,props.drawing]);
 return <div className="map-wrap"><div className="roads-map" ref={host} aria-label="Map of road image camera locations"/><p className="map-note">Coordinate canvas · No basemap configured</p></div>;
}
