import {createContext,useContext} from 'react';
import type {Area} from '../types/api';
type WorkspaceArea = {areas:Area[];area?:Area;token?:string;loading:boolean;error:string;select:(a:Area)=>void};
export const WorkspaceAreaContext=createContext<WorkspaceArea|undefined>(undefined);
export function useWorkspaceArea() {
  const value=useContext(WorkspaceAreaContext);
  if(!value)throw new Error('WorkspaceAreaProvider is required');
  return value;
}
