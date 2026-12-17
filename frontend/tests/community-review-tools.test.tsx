import {afterEach,describe,expect,it,vi} from 'vitest';
import {cleanup,fireEvent,render,screen} from '@testing-library/react';
import * as roads from '../src/features/roads/ReviewTools';
import * as nutrition from '../src/features/nutrition/ReviewTools';
import * as sanitation from '../src/features/sanitation/ReviewTools';
import * as education from '../src/features/education/ReviewTools';

afterEach(cleanup);
const cases=[
  {domain:'roads' as const,tools:roads,type:'POTHOLE'},
  {domain:'nutrition' as const,tools:nutrition,type:'RICE'},
  {domain:'sanitation' as const,tools:sanitation,type:'OVERFLOWING_BIN'},
  {domain:'education' as const,tools:education,type:'CRACK'},
];
describe.each(cases)('$domain review suggestions',({domain,tools,type})=>{
  it('requires explicit review before adding a real suggestion',()=>{
    const onAdd=vi.fn();
    const candidate={type,label:type,score:0.42,box:{x:0.1,y:0.2,width:0.3,height:0.4}};
    render(<tools.SuggestionPanel domain={domain} analysis={{status:'REVIEW_REQUIRED',reason:null,candidates:[candidate]}} onAdd={onAdd}/>);
    expect(onAdd).not.toHaveBeenCalled();
    expect(screen.getByText(/Unconfirmed/)).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button',{name:'Add to review draft'}));
    expect(onAdd).toHaveBeenCalledWith(candidate);
  });
  it('supports abstention without adding a candidate',()=>{
    render(<tools.SuggestionPanel domain={domain} analysis={{status:'ABSTAINED',reason:'Unavailable',candidates:[]}} onAdd={vi.fn()}/>);
    expect(screen.getByRole('status')).toHaveTextContent('No suggestion');
    expect(screen.queryByRole('button',{name:'Add to review draft'})).toBeNull();
  });
});
it('validates keyboard annotation bounds before applying a box',()=>{
  const onChange=vi.fn();
  render(<roads.BoxFields onChange={onChange}/>);
  fireEvent.click(screen.getByText('Enter a box using the keyboard'));
  for(const [label,value] of [['Left (%)','80'],['Top (%)','10'],['Width (%)','30'],['Height (%)','20']])
    fireEvent.change(screen.getByLabelText(label),{target:{value}});
  fireEvent.click(screen.getByRole('button',{name:'Apply box'}));
  expect(onChange).not.toHaveBeenCalled();
  fireEvent.change(screen.getByLabelText('Width (%)'),{target:{value:'20'}});
  fireEvent.click(screen.getByRole('button',{name:'Apply box'}));
  expect(onChange).toHaveBeenCalledWith({x:.8,y:.1,width:.2,height:.2});
});
