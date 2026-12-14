import {useEffect,useRef} from 'react';
import maplibregl,{type Map as MLMap} from 'maplibre-gl';
import 'maplibre-gl/dist/maplibre-gl.css';

export type HeatLayer='temperature-overlay.png'|'ndvi-overlay.png'|'hotspot-overlay.png'|'hot-low-vegetation-overlay.png';
type Props={bbox?:number[];url?:string;layer:HeatLayer};
export function HeatMap({bbox,url,layer}:Props){
 const host=useRef<HTMLDivElement>(null),mapRef=useRef<MLMap|null>(null),urlRef=useRef(url);
 useEffect(()=>{urlRef.current=url},[url]);
 useEffect(()=>{if(!host.current)return;const map=new maplibregl.Map({container:host.current,style:{version:8,sources:{},layers:[{id:'background',type:'background',paint:{'background-color':'#101923'}}]},center:[72.91,19.1275],zoom:12,attributionControl:false});mapRef.current=map;map.addControl(new maplibregl.NavigationControl({showCompass:false}),'top-right');map.on('load',()=>{if(!bbox||bbox.length!==4||!urlRef.current)return;const [west,south,east,north]=bbox;map.addSource('heat-overlay',{type:'image',url:urlRef.current,coordinates:[[west,north],[east,north],[east,south],[west,south]]});map.addLayer({id:'heat-overlay-layer',type:'raster',source:'heat-overlay',paint:{'raster-opacity':.82}})});return()=>{map.remove();mapRef.current=null}},[bbox]);
 useEffect(()=>{const map=mapRef.current;if(!map?.isStyleLoaded()||!url||!bbox||bbox.length!==4)return;const [west,south,east,north]=bbox;const source=map.getSource('heat-overlay') as maplibregl.ImageSource|undefined;if(!source){map.addSource('heat-overlay',{type:'image',url,coordinates:[[west,north],[east,north],[east,south],[west,south]]});map.addLayer({id:'heat-overlay-layer',type:'raster',source:'heat-overlay',paint:{'raster-opacity':layer.includes('hot')?.92:.82}});return}source.updateImage({url,coordinates:[[west,north],[east,north],[east,south],[west,south]]});if(map.getLayer('heat-overlay-layer'))map.setPaintProperty('heat-overlay-layer','raster-opacity',layer.includes('hot')?.92:.82)},[url,layer,bbox]);
 return <div className="map-wrap"><div ref={host} className="map" aria-label={`Interactive Heat ${layer.replaceAll('-',' ').replace('.png','')} layer`}/><div className="map-note">{bbox?'Heat raster overlay · EPSG:4326 extent':'Run analysis to load the selected Heat raster'}</div></div>
}
