import { describe, expect, it } from 'vitest';
import { safeReturnPath } from '../src/services/authNavigation';

describe('OIDC return navigation', () => {
  it.each(['/', '/water', '/flood', '/heat', '/atmosphere', '/roads', '/nutrition',
    '/intelligence', '/sanitation', '/education', '/development'])( 'preserves the registered route %s', route => {
    expect(safeReturnPath(route)).toBe(route);
  });
  it('preserves application query and fragment', () => {
    expect(safeReturnPath('/water?view=map#results')).toBe('/water?view=map#results');
  });
  it.each(['https://evil.example', '//evil.example', '/\\evil.example', '/auth/callback',
    '/%2f%2fevil.example', '/unknown', '/water\n//evil.example', null])('rejects unsafe return state %s', value => {
    expect(safeReturnPath(value)).toBe('/');
  });
});
