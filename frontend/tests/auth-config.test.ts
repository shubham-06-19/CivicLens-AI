import { afterEach, describe, expect, it, vi } from 'vitest';

const oidc = vi.hoisted(() => ({ settings: vi.fn(), signIn: vi.fn(), callback: vi.fn() }));
vi.mock('oidc-client-ts', () => ({
  UserManager: class {
    constructor(settings: unknown) { oidc.settings(settings); }
    signinRedirect = oidc.signIn;
    signinRedirectCallback = oidc.callback;
  },
  WebStorageStateStore: class {},
}));

afterEach(() => { vi.unstubAllEnvs(); vi.resetModules(); window.history.replaceState({}, '', '/'); });

describe('OIDC configuration', () => {
  it('uses the fixed callback, authorization code with PKCE, and safe workspace state', async () => {
    vi.stubEnv('VITE_OIDC_ISSUER', 'http://localhost:8180/realms/civiclens');
    vi.stubEnv('VITE_OIDC_CLIENT_ID', 'civiclens-frontend');
    window.history.replaceState({}, '', '/heat?view=map');
    const { signIn, completeSignIn } = await import('../src/services/auth');
    expect(oidc.settings).toHaveBeenCalledWith(expect.objectContaining({
      client_id: 'civiclens-frontend', redirect_uri: `${location.origin}/auth/callback`,
      response_type: 'code', disablePKCE: false, scope: 'openid',
    }));
    void signIn();
    expect(oidc.signIn).toHaveBeenCalledWith({ state: { returnTo: '/heat?view=map' } });
    const result = Promise.resolve({});
    oidc.callback.mockReturnValue(result);
    expect(completeSignIn()).toBe(completeSignIn());
    expect(oidc.callback).toHaveBeenCalledTimes(1);
  });
});
