const routes = new Set(['/', '/water', '/flood', '/heat', '/atmosphere', '/nutrition', '/roads',
  '/intelligence', '/sanitation', '/education', '/development']);

/** Only return to registered application routes after OIDC completes. */
export function safeReturnPath(value: unknown): string {
  if (typeof value !== 'string' || !value.startsWith('/') || value.startsWith('//') || value.includes('\\') ||
      Array.from(value).some(char => char.charCodeAt(0) < 32 || char.charCodeAt(0) === 127)) return '/';
  try {
    const url = new URL(value, 'https://civiclens.invalid');
    if (url.origin !== 'https://civiclens.invalid' || !routes.has(url.pathname)) return '/';
    return url.pathname + url.search + url.hash;
  } catch { return '/'; }
}
