import type { CivicIconName } from '../components/CivicIcon';
export const investigations: {path: string; label: string; icon: CivicIconName; group: 'Environment'|'Community'}[] = [
  {path:'water',label:'Water bodies',icon:'water',group:'Environment'},
  {path:'flood',label:'Flood monitoring',icon:'flood',group:'Environment'},
  {path:'heat',label:'Urban heat',icon:'heat',group:'Environment'},
  {path:'atmosphere',label:'Atmosphere',icon:'atmosphere',group:'Environment'},
  {path:'development',label:'Development',icon:'development',group:'Environment'},
  {path:'roads',label:'Road conditions',icon:'roads',group:'Community'},
  {path:'nutrition',label:'School meals',icon:'nutrition',group:'Community'},
  {path:'sanitation',label:'Sanitation',icon:'sanitation',group:'Community'},
  {path:'education',label:'School facilities',icon:'education',group:'Community'},
];
export function routeLabel(path: string) {
  return path === '/' ? 'Explore' : path === '/intelligence' ? 'Ask CivicLens' :
    investigations.find(item => '/'+item.path === path)?.label ?? 'Workspace';
}
