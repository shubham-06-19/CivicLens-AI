import { UserManager, WebStorageStateStore } from 'oidc-client-ts';
import { safeReturnPath } from './authNavigation';
const issuer=import.meta.env.VITE_OIDC_ISSUER, clientId=import.meta.env.VITE_OIDC_CLIENT_ID;
export const authEnabled=Boolean(issuer&&clientId);
export const auth=authEnabled?new UserManager({authority:issuer,client_id:clientId,redirect_uri:`${location.origin}/auth/callback`,post_logout_redirect_uri:`${location.origin}/`,response_type:'code',disablePKCE:false,scope:'openid',userStore:new WebStorageStateStore({store:window.sessionStorage})}):null;

export function signIn() {
  return auth?.signinRedirect({state:{returnTo:safeReturnPath(location.pathname+location.search+location.hash)}});
}

// React StrictMode can mount the callback twice; an OIDC code can only be used once.
let callback: ReturnType<UserManager['signinRedirectCallback']> | undefined;
export function completeSignIn() {
  if (!auth) return Promise.reject(new Error('Sign-in is not configured'));
  return callback ??= auth.signinRedirectCallback();
}
