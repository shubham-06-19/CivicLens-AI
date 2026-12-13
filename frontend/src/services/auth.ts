import { UserManager, WebStorageStateStore } from 'oidc-client-ts';
const issuer=import.meta.env.VITE_OIDC_ISSUER, clientId=import.meta.env.VITE_OIDC_CLIENT_ID;
export const authEnabled=Boolean(issuer&&clientId);
export const auth=authEnabled?new UserManager({authority:issuer,client_id:clientId,redirect_uri:`${location.origin}/auth/callback`,post_logout_redirect_uri:location.origin,response_type:'code',scope:'openid profile',userStore:new WebStorageStateStore({store:window.sessionStorage})}):null;
