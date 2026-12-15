import {useEffect,useRef} from 'react';
import maplibregl,{type FilterSpecification,type Map as MLMap} from 'maplibre-gl';
import 'maplibre-gl/dist/maplibre-gl.css';

type Props={drawing:boolean;points:number[][];area?:GeoJSON.Polygon|GeoJSON.MultiPolygon;findings?:GeoJSON.FeatureCollection;onPoint:(point:number[])=>void};
export function AtmosphereMap({drawing,points,area,findings,onPoint}:Props){
  const host=useRef<HTMLDivElement>(null),map=useRef<MLMap|null>(null),drawingRef=useRef(drawing),pointRef=useRef(onPoint);
  useEffect(()=>{drawingRef.current=drawing;pointRef.current=onPoint},[drawing,onPoint]);
  useEffect(()=>{
    if(!host.current)return;
    const instance=new maplibregl.Map({container:host.current,style:{version:8,sources:{},layers:[{id:'background',type:'background',paint:{'background-color':'#101923'}}]},center:[72.9,19.0],zoom:7});
    map.current=instance;
    instance.on('click',e=>{if(drawingRef.current)pointRef.current([e.lngLat.lng,e.lngLat.lat])});
    instance.on('load',()=>{
      instance.addSource('atmosphere-aoi',{type:'geojson',data:{type:'FeatureCollection',features:[]}});
      instance.addLayer({id:'atmosphere-aoi-fill',type:'fill',source:'atmosphere-aoi',paint:{'fill-color':'#42c7b1','fill-opacity':.12}});
      instance.addLayer({id:'atmosphere-aoi-line',type:'line',source:'atmosphere-aoi',paint:{'line-color':'#73e2ce','line-width':2}});
      instance.addSource('atmosphere-findings',{type:'geojson',data:{type:'FeatureCollection',features:[]}});
      const areaFilter:FilterSpecification=['match',['geometry-type'],['Polygon','MultiPolygon'],true,false];
      instance.addLayer({id:'atmosphere-cells',type:'fill',source:'atmosphere-findings',filter:areaFilter,paint:{'fill-color':'#e48b44','fill-opacity':.45}});
      instance.addLayer({id:'atmosphere-cell-outline',type:'line',source:'atmosphere-findings',filter:areaFilter,paint:{'line-color':'#ffc27e','line-width':1.5}});
      instance.addLayer({id:'atmosphere-points',type:'circle',source:'atmosphere-findings',filter:['==',['geometry-type'],'Point'],paint:{'circle-radius':5,'circle-color':'#f7b267','circle-stroke-color':'#fff','circle-stroke-width':1}});
    });
    return()=>{instance.remove();map.current=null};
  },[]);
  useEffect(()=>{
    const instance=map.current;if(!instance?.isStyleLoaded()||!instance.getSource('atmosphere-aoi'))return;
    const polygon:GeoJSON.Polygon|undefined=points.length>=3?{type:'Polygon',coordinates:[[...points,points[0]]]}:undefined;
    const geometry=area||polygon;
    const data:GeoJSON.FeatureCollection={type:'FeatureCollection',features:geometry?[{type:'Feature',properties:{kind:'area-of-interest'},geometry}]:[]};
    (instance.getSource('atmosphere-aoi') as maplibregl.GeoJSONSource).setData(data);
  },[area,points]);
  useEffect(()=>{
    const instance=map.current;if(!instance?.isStyleLoaded()||!instance.getSource('atmosphere-findings'))return;
    (instance.getSource('atmosphere-findings') as maplibregl.GeoJSONSource).setData(findings||{type:'FeatureCollection',features:[]});
  },[findings]);
  return <div className="map-wrap"><div ref={host} className={'map'+(drawing?' map-drawing':'')} aria-label="Atmospheric regional map"/><div className="map-note">{drawing?'Click vertices to outline an area':'AOT cells and quality-masked coverage'}</div></div>;
}
