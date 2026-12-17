/** Download only through the existing authorized artifact endpoint. */
export async function downloadArtifact(id:string,name:string,token:string){
 const base=(import.meta.env.VITE_API_BASE_URL||'').replace(/\/$/,'');
 const response=await fetch(base+'/api/v1/artifacts/'+encodeURIComponent(id)+'/content',{headers:{Authorization:'Bearer '+token}});
 if(!response.ok)throw new Error('This file is unavailable or you do not have access.');
 const url=URL.createObjectURL(await response.blob());
 const link=document.createElement('a');link.href=url;link.download=name;link.click();
 window.setTimeout(()=>URL.revokeObjectURL(url),1000);
}
