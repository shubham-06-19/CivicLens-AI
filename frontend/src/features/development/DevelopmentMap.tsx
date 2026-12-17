import {useEffect,useRef} from 'react';
import maplibregl from 'maplibre-gl';
import 'maplibre-gl/dist/maplibre-gl.css';

export type Corners=[number,number][];
export function DevelopmentMap({image,overlay,corners,label}:{image?:string;overlay?:string;corners:Corners;label:string}){
  const host=useRef<HTMLDivElement>(null);
  useEffect(()=>{
    if(!host.current||!image||corners.length!==4)return;
    const c=corners as [[number,number],[number,number],[number,number],[number,number]];
    const map=new maplibregl.Map({container:host.current,style:{version:8,sources:{},
      layers:[{id:'background',type:'background',paint:{'background-color':'#e8eef0'}}]},
      center:c[0],zoom:12,attributionControl:false});
    map.addControl(new maplibregl.NavigationControl({showCompass:false}));
    map.on('load',()=>{
      map.addSource('observation',{type:'image',url:image,coordinates:c});
      map.addLayer({id:'observation',type:'raster',source:'observation',paint:{'raster-fade-duration':0}});
      if(overlay){map.addSource('change',{type:'image',url:overlay,coordinates:c});
        map.addLayer({id:'change',type:'raster',source:'change',paint:{'raster-fade-duration':0}})}
      const xs=c.map(p=>p[0]),ys=c.map(p=>p[1]);
      map.fitBounds([[Math.min(...xs),Math.min(...ys)],[Math.max(...xs),Math.max(...ys)]],{padding:18,duration:0});
    });
    return()=>map.remove();
  },[image,overlay,corners]);
  return <div className="development-map" ref={host} aria-label={label}/>;
}
