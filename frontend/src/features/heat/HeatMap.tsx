import {useEffect,useRef} from 'react';
import maplibregl,{type Map as MLMap} from 'maplibre-gl';
import 'maplibre-gl/dist/maplibre-gl.css';

export type HeatLayer='temperature-overlay.png'|'ndvi-overlay.png'|'hotspot-overlay.png'|'hot-low-vegetation-overlay.png';
type Props={bbox?:number[];url?:string;layer:HeatLayer;drawing?:boolean;points?:number[][];onPoint?:(point:number[])=>void};
export function HeatMap({bbox,url,layer,drawing=false,points=[],onPoint}:Props){
 const host=useRef<HTMLDivElement>(null),mapRef=useRef<MLMap|null>(null),urlRef=useRef(url);
 const drawRef=useRef(drawing),pointRef=useRef(onPoint);
 useEffect(()=>{drawRef.current=drawing;pointRef.current=onPoint},[drawing,onPoint]);
 useEffect(()=>{urlRef.current=url},[url]);
 useEffect(()=>{if(!host.current)return;const map=new maplibregl.Map({container:host.current,style:{version:8,sources:{},layers:[{id:'background',type:'background',paint:{'background-color':'#101923'}}]},center:[72.91,19.1275],zoom:12,attributionControl:false});mapRef.current=map;map.addControl(new maplibregl.NavigationControl({showCompass:false}),'top-right');map.on('click',e=>{if(drawRef.current)pointRef.current?.([e.lngLat.lng,e.lngLat.lat])});map.on('load',()=>{map.addSource('heat-aoi',{type:'geojson',data:{type:'FeatureCollection',features:[]}});map.addLayer({id:'heat-aoi-line',type:'line',source:'heat-aoi',paint:{'line-color':'#77d9ca','line-width':2}});if(!bbox||bbox.length!==4||!urlRef.current)return;const [west,south,east,north]=bbox;map.addSource('heat-overlay',{type:'image',url:urlRef.current,coordinates:[[west,north],[east,north],[east,south],[west,south]]});map.addLayer({id:'heat-overlay-layer',type:'raster',source:'heat-overlay',paint:{'raster-opacity':.82}})});return()=>{map.remove();mapRef.current=null}},[bbox]);
 useEffect(()=>{const source=mapRef.current?.getSource('heat-aoi') as maplibregl.GeoJSONSource|undefined;if(!source)return;source.setData({type:'FeatureCollection',features:points.length>=3?[{type:'Feature',properties:{},geometry:{type:'Polygon',coordinates:[[...points,points[0]]]}}]:[]})},[points,bbox]);
 useEffect(()=>{const map=mapRef.current;if(!map?.isStyleLoaded()||!url||!bbox||bbox.length!==4)return;const [west,south,east,north]=bbox;const source=map.getSource('heat-overlay') as maplibregl.ImageSource|undefined;if(!source){map.addSource('heat-overlay',{type:'image',url,coordinates:[[west,north],[east,north],[east,south],[west,south]]});map.addLayer({id:'heat-overlay-layer',type:'raster',source:'heat-overlay',paint:{'raster-opacity':layer.includes('hot')?.92:.82}});return}source.updateImage({url,coordinates:[[west,north],[east,north],[east,south],[west,south]]});if(map.getLayer('heat-overlay-layer'))map.setPaintProperty('heat-overlay-layer','raster-opacity',layer.includes('hot')?.92:.82)},[url,layer,bbox]);
 return <div className="map-wrap"><div ref={host} className={'map'+(drawing?' map-drawing':'')} aria-label={`Interactive Heat ${layer.replaceAll('-',' ').replace('.png','')} layer`}/><div className="map-note">{drawing?'Click vertices to outline an area':bbox?'Heat raster overlay · EPSG:4326 extent':'Run analysis to load the selected Heat raster'}</div></div>
}
