import {fireEvent,render,screen,waitFor} from '@testing-library/react';
import {describe,expect,it,vi} from 'vitest';
import {LocationPicker} from './LocationPicker';
import {AnalysisGuide,DateChoice,JobProgress,FindingSummary} from './WorkflowUI';
import {api} from '../services/api';
vi.mock('../services/api',()=>({api:{createArea:vi.fn()}}));
const area={id:'a1',name:'Central',geometry:{type:'Polygon' as const,coordinates:[[[72,19],[73,19],[73,20],[72,19]]]}};
describe('shared workflow controls',()=>{
  it('selects only an authorized saved area',()=>{
    const select=vi.fn();
    render(<LocationPicker areas={[area]} token="test" onSelect={select} onDrawing={vi.fn()} points={[]} onPoints={vi.fn()}/>);
    fireEvent.change(screen.getByLabelText('Saved area'),{target:{value:'a1'}});
    expect(select).toHaveBeenCalledWith(area);
  });
  it('validates coordinate entry and saves a named polygon',async()=>{
    const onPoints=vi.fn(),onSelect=vi.fn();
    const {rerender}=render(<LocationPicker areas={[]} token="test" onSelect={onSelect} onDrawing={vi.fn()} points={[]} onPoints={onPoints}/>);
    fireEvent.click(screen.getByRole('button',{name:'Draw new area'}));
    fireEvent.click(screen.getByText('Enter coordinates instead'));
    fireEvent.change(screen.getByLabelText('Longitude'),{target:{value:'200'}});
    fireEvent.change(screen.getByLabelText('Latitude'),{target:{value:'19'}});
    fireEvent.click(screen.getByRole('button',{name:'Add point'}));
    expect(screen.getByRole('alert')).toHaveTextContent('longitude');
    fireEvent.change(screen.getByLabelText('Area name'),{target:{value:'Central'}});
    rerender(<LocationPicker areas={[]} token="test" onSelect={onSelect} onDrawing={vi.fn()} points={area.geometry.coordinates[0].slice(0,3)} onPoints={onPoints}/>);
    vi.mocked(api.createArea).mockResolvedValue(area);
    fireEvent.click(screen.getByRole('button',{name:'Save area'}));
    await waitFor(()=>expect(onSelect).toHaveBeenCalledWith(area));
    expect(api.createArea).toHaveBeenCalledWith({name:'Central',geometry:area.geometry},'test');
  });
  it('prevents invalid submission and labels insufficient findings',()=>{
    const submit=vi.fn();
    render(<><AnalysisGuide title="Dates" canSubmit={false} onSubmit={submit}><DateChoice label="Date" value="2025-03-12" onChange={vi.fn()}/></AnalysisGuide>
      <FindingSummary title="Water" status="insufficient"/></>);
    expect(screen.getByRole('button',{name:'Start analysis'})).toBeDisabled();
    expect(screen.getByLabelText('Date')).toHaveValue('2025-03-12');
    expect(screen.getByText('Not enough data')).toBeInTheDocument();
  });
  it('announces progress and allows supported cancellation',()=>{
    const cancel=vi.fn();
    render(<JobProgress job={{jobId:'j',state:'RUNNING',progress:42,attempt:1,createdAt:'2025-01-01'}} onCancel={cancel}/>);
    expect(screen.getByRole('progressbar')).toHaveValue(42);
    fireEvent.click(screen.getByRole('button',{name:'Cancel analysis'}));expect(cancel).toHaveBeenCalledOnce();
  });
});
