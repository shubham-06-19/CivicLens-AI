import {describe,expect,it} from 'vitest';
import {validAtmosphereDates} from '../src/features/atmosphere/dateValidation';

describe('atmosphere date validation',()=>{
  it('accepts two past observations within a year',()=>expect(validAtmosphereDates('2025-01-17','2025-01-01','2026-12-15')).toBe(true));
  it('rejects future observations and distant comparisons',()=>{
    expect(validAtmosphereDates('2026-12-16','','2026-12-15')).toBe(false);
    expect(validAtmosphereDates('2024-01-01','2025-02-01','2026-12-15')).toBe(false);
    expect(validAtmosphereDates('2025-02-31','','2026-12-15')).toBe(false);
  });
});
