import type {ReactNode} from 'react';
export function State({title,children,kind='empty'}:{title:string;children:ReactNode;kind?:'empty'|'error'|'loading'}){return <section className={`state state-${kind}`} role={kind==='error'?'alert':'status'}><span className="state-mark">{kind==='loading'?'◌':kind==='error'?'!':'—'}</span><div><h3>{title}</h3><p>{children}</p></div></section>}
