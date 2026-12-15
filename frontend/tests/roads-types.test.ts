import {describe,expect,it} from 'vitest';
import {normalizedBox} from '../src/features/roads/roadTypes';

describe('road review boxes',()=>{
 it('normalizes drag direction and bounds',()=>{
  expect(normalizedBox(.8,.7,.2,.1)).toEqual({x:.2,y:.1,width:.6000000000000001,height:.6});
  expect(normalizedBox(-1,-1,2,2)).toEqual({x:0,y:0,width:1,height:1});
 });
 it('rejects empty or nonfinite boxes',()=>{
  expect(normalizedBox(0,0,0,1)).toBeNull();
  expect(normalizedBox(NaN,0,1,1)).toBeNull();
 });
});
