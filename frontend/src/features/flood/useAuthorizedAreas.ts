import {useEffect,useState} from 'react';
import {waterApi} from '../../services/api';
import type {Area} from '../../types/api';

export function useAuthorizedAreas(token?:string, enabled=true){
 const [areas,setAreas]=useState<Area[]>([]),[loading,setLoading]=useState(false),[areaError,setAreaError]=useState('');
 useEffect(()=>{
  if(!token||!enabled){setAreas([]);setLoading(false);setAreaError('');return}
  let active=true;setLoading(true);setAreaError('');
  void waterApi.areas(token).then(rows=>{if(active)setAreas(rows)}).catch(()=>{if(active){setAreas([]);setAreaError('Saved areas could not be loaded. Try signing in again or refreshing.')}}).finally(()=>{if(active)setLoading(false)});
  return()=>{active=false};
 },[token,enabled]);
 return {areas,setAreas,loading,areaError};
}
