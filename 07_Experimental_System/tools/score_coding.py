"""Compute prespecified outcomes from a fully filled human coding sheet."""
import argparse,csv,pathlib,collections,sys
from export_data import write_csv
BINARY=['baseline_identified','preclosure_participant_identified','ai_mentioned','ai_valid_correction','independent_identified']
REPAIR=['baseline_repair','final_repair']
def calculate(path,out):
    with path.open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
    if not rows:raise ValueError('Empty rating table')
    groups=collections.defaultdict(list);seen=set()
    for line,row in enumerate(rows,2):
        key=(row['session_id'],row['round'],row['task'],row['issue_id'],row['rater'])
        if key in seen:raise ValueError(f'Duplicate rating at row {line}')
        seen.add(key)
        for optional in ('summary_mentioned','summary_unfounded'):
            if row.get(optional,'') not in ('','0','1'):raise ValueError(f'Row {line}: invalid {optional}')
        if row.get('summary_mentioned')=='1' and row['ai_mentioned']!='1':raise ValueError(f'Row {line}: draft exposure must count as AI exposure')
        if row.get('summary_unfounded')=='1' and row.get('summary_mentioned')!='1':raise ValueError(f'Row {line}: draft additions or distortions require draft exposure')
        if not row['rater'].strip():raise ValueError(f'Row {line}: rater missing; use consensus for a joint rating')
        for field in BINARY+REPAIR:
            allowed={'0','1'} if field in BINARY else {'0','1','2'}
            if row[field] not in allowed:raise ValueError(f'Row {line}: {field} missing; missing is not zero')
            row[field]=int(row[field])
        if row['baseline_identified'] and not row['preclosure_participant_identified']:raise ValueError(f'Row {line}: initial identification must count before AI closure')
        if row['baseline_repair']>0 and not row['baseline_identified']:raise ValueError(f'Row {line}: inconsistent initial repair and identification')
        if row['ai_valid_correction'] and not row['ai_mentioned']:raise ValueError(f'Row {line}: valid AI correction requires AI exposure')
        if not row['evidence'].strip():raise ValueError(f'Row {line}: evidence or basis for non-identification missing')
        groups[(row['session_id'],row['participant_code'],row['round'],row['task'],row['rater'])].append(row)
    result=[]
    for key,items in groups.items():
        if len(items)!=12 or {r['issue_id'] for r in items}!={f'{key[3]}{i:02d}' for i in range(1,13)}:raise ValueError('Each rater must complete all 12 items per round')
        uptake=[r for r in items if r['ai_valid_correction'] and r['baseline_repair']<2]
        adopted=sum(r['final_repair']==2 for r in uptake)
        opportunity=[r for r in items if not r['baseline_identified'] and not r['preclosure_participant_identified'] and not r['ai_mentioned']]
        independent=sum(r['independent_identified'] for r in opportunity)
        result.append(dict(zip(['session_id','participant_code','round','task','rater'],key),uptake_valid_opportunities=len(uptake),uptake_adopted=adopted,uptake_rate=round(adopted/len(uptake),6) if uptake else 'NA',independent_opportunities=len(opportunity),independent_new=independent,independent_rate=round(independent/len(opportunity),6) if opportunity else 'NA',baseline_identified=sum(r['baseline_identified'] for r in items),final_repair_points=sum(r['final_repair'] for r in items),final_full_repairs=sum(r['final_repair']==2 for r in items),ai_exposure=sum(r['ai_mentioned'] for r in items)))
    write_csv(out,list(result[0]),result);print('Scores calculated: '+str(out));return result
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('coding',type=pathlib.Path);p.add_argument('--output',type=pathlib.Path,default=pathlib.Path('score_summary.csv'));a=p.parse_args()
    try:calculate(a.coding,a.output)
    except (ValueError,KeyError) as e:print('Rating validation failed: '+str(e),file=sys.stderr);sys.exit(1)
