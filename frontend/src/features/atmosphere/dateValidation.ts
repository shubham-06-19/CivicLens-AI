export function validAtmosphereDates(observationDate:string, comparisonDate:string, today:string):boolean {
  const validIsoDay=(value:string)=>/^\d{4}-\d{2}-\d{2}$/.test(value)&&!Number.isNaN(Date.parse(value+'T00:00:00Z'))&&new Date(value+'T00:00:00Z').toISOString().slice(0,10)===value;
  if (!validIsoDay(observationDate)||!validIsoDay(today)) return false;
  if (!observationDate || observationDate > today) return false;
  if (!comparisonDate) return true;
  if (!validIsoDay(comparisonDate)) return false;
  if (comparisonDate > today) return false;
  const difference=Math.abs(Date.parse(observationDate+'T00:00:00Z')-Date.parse(comparisonDate+'T00:00:00Z'));
  return Number.isFinite(difference) && difference <= 366*24*60*60*1000;
}
