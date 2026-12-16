import {fireEvent, render, screen} from '@testing-library/react';
import {describe, expect, it, vi} from 'vitest';
import {VisualSuggestions} from './VisualSuggestions';
import {validSuggestions, type CandidateAnalysis} from './visualSuggestionTypes';

const candidate={type:'POTHOLE',label:'pothole in road',score:0.17,box:{x:0.1,y:0.2,width:0.3,height:0.4}};
const analysis:CandidateAnalysis={status:'REVIEW_REQUIRED',reason:null,candidates:[candidate]};
describe('visual suggestions',()=>{
  it('only offers domain-valid, bounded candidates for explicit review',()=>{
    expect(validSuggestions(analysis,'roads')).toEqual([candidate]);
    expect(validSuggestions(analysis,'education')).toEqual([]);
    expect(validSuggestions({...analysis,status:'ABSTAINED'},'roads')).toEqual([]);
    expect(validSuggestions({...analysis,candidates:[{...candidate,box:{...candidate.box,width:2}}]},'roads')).toEqual([]);
    const add=vi.fn();
    render(<VisualSuggestions analysis={analysis} domain="roads" onAdd={add}/>);
    expect(add).not.toHaveBeenCalled();
    fireEvent.click(screen.getByText('Add to review draft'));
    expect(add).toHaveBeenCalledWith(candidate);
    expect(screen.getByText(/uncalibrated/)).toBeInTheDocument();
  });
});
