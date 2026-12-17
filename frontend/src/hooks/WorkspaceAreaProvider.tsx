import {useEffect,useState,type ReactNode} from 'react';
import {WorkspaceAreaContext} from './workspaceAreaContext';
import type {Area} from '../types/api';
import {auth} from '../services/auth';

/** In-memory, authenticated workspace selection. Domain forms retain their own inputs until integrated. */
export function WorkspaceAreaProvider({children}:{children:ReactNode}) {
  const [areas,setAreas]=useState<Area[]>([]),[area,setArea]=useState<Area>(),[token,setToken]=useState<string>();
  const [loading,setLoading]=useState(false),[error,setError]=useState('');
  useEffect(()=>{
    let active=true;
    const update=(user:Awaited<ReturnType<NonNullable<typeof auth>['getUser']>>)=>{
      if(!active)return;setToken(user&&!user.expired?user.access_token:undefined);
      if(!user||user.expired){setAreas([]);setArea(undefined);setLoading(false);}
    };
    void auth?.getUser().then(update).catch(()=>{if(active)setError('Sign-in status is unavailable.');});
    auth?.events.addUserLoaded(update);auth?.events.addUserUnloaded(unloaded);
    function unloaded(){update(null);}
    return()=>{active=false;auth?.events.removeUserLoaded(update);auth?.events.removeUserUnloaded(unloaded);};
  },[]);
  useEffect(()=>{
    if(!token)return;
    const controller=new AbortController();setLoading(true);setError('');
    void fetch('/api/v1/roads/areas',{headers:{Authorization:'Bearer '+token},signal:controller.signal})
      .then(r=>{if(!r.ok)throw new Error('Saved areas could not be loaded.');return r.json() as Promise<Area[]>;})
      .then(rows=>{if(!controller.signal.aborted){setAreas(rows);setArea(old=>rows.find(a=>a.id===old?.id));}})
      .catch(e=>{if(!controller.signal.aborted)setError(e instanceof Error?e.message:'Saved areas unavailable.');})
      .finally(()=>{if(!controller.signal.aborted)setLoading(false);});
    return()=>controller.abort();
  },[token]);
  function select(next:Area){setArea(next);setAreas(old=>[next,...old.filter(a=>a.id!==next.id)]);}
  return <WorkspaceAreaContext.Provider value={{areas,area,token,loading,error,select}}>{children}</WorkspaceAreaContext.Provider>;
}
