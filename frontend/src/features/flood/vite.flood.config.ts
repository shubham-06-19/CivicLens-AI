import {defineConfig} from 'vite';
import react from '@vitejs/plugin-react';

const root=new URL('.',import.meta.url).pathname;
export default defineConfig({root,plugins:[react()],build:{outDir:new URL('../../../dist/flood',import.meta.url).pathname,emptyOutDir:true},server:{host:'0.0.0.0',port:5173},preview:{host:'0.0.0.0',port:5173}});
