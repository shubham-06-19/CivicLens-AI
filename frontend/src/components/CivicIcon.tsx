import type { SVGProps } from 'react';

const paths = {
  explore: 'M3 6l6-3 6 3 6-3v15l-6 3-6-3-6 3z M9 3v15 M15 6v15',
  water: 'M12 3c-3 5-7 8-7 13a7 7 0 0014 0c0-5-4-8-7-13z',
  flood: 'M3 13l4-5 4 4 5-7 5 8 M3 17q3-3 6 0t6 0 6 0 M3 21q3-3 6 0t6 0 6 0',
  heat: 'M12 2v3 M12 19v3 M2 12h3 M19 12h3 M5 5l2 2 M17 17l2 2 M19 5l-2 2 M7 17l-2 2 M16 12a4 4 0 11-8 0 4 4 0 018 0z',
  atmosphere: 'M4 9h12a3 3 0 10-3-3 M3 13h16a3 3 0 110 6 M6 17h6a3 3 0 11-3 3',
  development: 'M3 21h18 M5 21V8l7-4v17 M12 10h7v11 M8 10v2 M8 15v2 M15 13h2 M15 17h2',
  roads: 'M7 3L3 21 M17 3l4 18 M12 3v3 M12 10v3 M12 17v4',
  nutrition: 'M5 3v6q0 3 3 3t3-3V3 M8 3v18 M19 3q-5 3-5 10h5 M19 3v18',
  sanitation: 'M4 7h16 M9 7V4h6v3 M6 7l1 14h10l1-14 M10 11v6 M14 11v6',
  education: 'M2 9l10-5 10 5-10 5z M6 11v6q6 5 12 0v-6 M22 9v7',
  intelligence: 'M12 3l2.5 6.5L21 12l-6.5 2.5L12 21l-2.5-6.5L3 12l6.5-2.5z',
  location: 'M12 22s7-7 7-13a7 7 0 10-14 0c0 6 7 13 7 13z M15 9a3 3 0 11-6 0 3 3 0 016 0z',
  menu: 'M3 6h18 M3 12h18 M3 18h18',
  arrow: 'M4 12h16 M14 6l6 6-6 6',
} as const;
export type CivicIconName = keyof typeof paths;
export function CivicIcon({name, ...props}: SVGProps<SVGSVGElement> & {name: CivicIconName}) {
  return <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor"
    strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" {...props}><path d={paths[name]}/></svg>;
}
