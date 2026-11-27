"""Local researcher coding UI. Scores require explicit human coding and evidence."""
import csv
import json
import os
import re
import sys
import uuid
from datetime import datetime

FIELDS = ['baseline_identified','baseline_repair','preclosure_participant_identified','ai_mentioned','ai_valid_correction','summary_mentioned','summary_unfounded','final_repair','independent_identified']
REPAIR = {'baseline_repair','final_repair'}
STYLE_FIELDS = ['support','scrutiny','respect','accuracy','scope','style_evidence']

def events_for(s):
    return [json.loads(line) for line in (s['dir']/'events.jsonl').read_text(encoding='utf-8').splitlines() if line.strip()]

def handle_research(route, d, sessions, root, record):
    sys.path.insert(0,str(root.parent/'tools'))
    from score_coding import calculate
    from export_data import export, write_csv, FIELDS as CSV_FIELDS
    if route == '/research/list':
        records=[]
        for s in sorted(sessions.values(),key=lambda value:value.get('started',0)):
            ratings=[]
            for path in (s['dir']/'ratings').glob('*.json'):
                r=json.loads(path.read_text(encoding='utf-8'))
                ratings.append({'round':r['round'],'rater':r['rater'],'status':r['status'],'score':r.get('score')})
            records.append({'id':s['id'],'code':s['code'],'version':s['version'],'mode':s['model_settings']['mode'],'test':s.get('is_test',False),'stage':s['stage'],'closed':s.get('closed',False),'ratings':ratings})
        return {'sessions':records}
    if route == '/research/export':
        data = root.parent/'study_data'
        out=root.parent/('export_'+datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+uuid.uuid4().hex[:6])
        export(data,out)
        return {'folder':str(out)}
    if route not in ('/research/read','/research/save','/research/score'):
        raise ValueError('Unknown researcher operation')
    s=sessions[d['session_id']]
    rnd=d['round']
    if type(rnd) is not int or rnd not in (1,2):raise ValueError('Invalid round')
    rater=d.get('rater','').strip()
    if not re.fullmatch('[A-Za-z0-9_-]{1,40}',rater):raise ValueError('Rater code may contain only letters, numbers, underscores or hyphens')
    all_events=events_for(s)
    created=next(e for e in all_events if e['event']=='session_created')
    task=created['sequence'][rnd-1][0]
    events=[e for e in all_events if e.get('round')==rnd]
    path=s['dir']/'ratings'/f'{rnd}_{rater}.json'
    rating=json.loads(path.read_text(encoding='utf-8')) if path.exists() else {'revision':0,'round':rnd,'rater':rater,'status':'draft','rows':[{k:'' for k in FIELDS+['evidence']} for _ in range(12)],'style':{k:'' for k in STYLE_FIELDS}}
    if route=='/research/read':
        audit=d.get('view')=='audit'
        allowed={'baseline_submitted','followup','revision_submitted','independent_submitted','review_amendment_added'}
        transcript=[]
        for e in events:
            kind=e['event']
            if audit:
                if kind not in allowed|{'summary_generated','review_saved','review_returned_to_chat','feedback_displayed','request_error','ai_request_failed'}:continue
                content=e.get('text') or e.get('generated_text') or e.get('error') or ''
                if kind=='followup':content='Participant: '+e['question']+'\nAI: '+e['answer']
            else:
                if kind not in allowed:continue
                content=e['question'] if kind=='followup' else e.get('text','')
            transcript.append({'event':kind,'time':e['time_utc'],'text':content,'source':e.get('source',''),'draft_id':e.get('draft_id','')})
        rubric=[]
        snapshot=json.loads((s['dir']/'protocol_snapshot.json').read_text(encoding='utf-8'))
        rubric_text=snapshot.get('rubric') or (root.parent/'research_materials'/'issue_reference.md').read_text(encoding='utf-8')
        for line in rubric_text.splitlines():
            cells=[v.strip() for v in line.strip('|').split('|')]
            if len(cells)==3 and re.fullmatch(task+r'\d{2}',cells[0]):rubric.append(dict(zip(['id','problem','repair'],cells)))
        follow=[e for e in events if e['event']=='followup']
        revisions=[e for e in events if e['event']=='revision_submitted']
        summaries=[e for e in events if e['event']=='summary_generated']
        metrics={'followup_turns':len(follow),'summary_count':len(summaries),'summary_wait_seconds':round(sum(e.get('latency_seconds',0) for e in summaries),3),'decision_seconds':revisions[-1].get('elapsed_seconds') if revisions else None,'final_edited':revisions[-1].get('edited') if revisions else None,'final_source':revisions[-1].get('source','participant_written') if revisions else None}
        return {'code':s['code'],'task':task,'version':s['version'],'round':rnd,'rating':rating,'rubric':rubric,'transcript':transcript,'metrics':metrics,'complete':any(e['event']=='independent_submitted' for e in events),'audit':audit,'review_enabled':s.get('review_enabled',False)}
    rows=d.get('rows')
    if not isinstance(rows,list) or len(rows)!=12:raise ValueError('All 12 items are required per round')
    if d.get('revision')!=rating['revision']:raise ValueError('Rating changed in another tab; reload before editing')
    clean=[]
    for i,row in enumerate(rows,1):
        item={k:str(row.get(k,'')) for k in FIELDS+['evidence']}
        for field in FIELDS:
            if item[field] not in ({'','0','1','2'} if field in REPAIR else {'','0','1'}):raise ValueError(f'Item {i}: invalid {field}')
        if len(item['evidence'])>12000:raise ValueError('Evidence too long')
        item.update(session_id=s['id'],participant_code=s['code'],round=rnd,task=task,issue_id=f'{task}{i:02d}',rater=rater)
        clean.append(item)
    style={k:str(d.get('style',{}).get(k,'')) for k in STYLE_FIELDS}
    if any(style[k] not in {'','1','2','3','4','5','6','7'} for k in ('support','scrutiny','respect')):raise ValueError('Style ratings must be 1–7 or blank')
    if any(style[k] not in {'','yes','no','uncertain'} for k in ('accuracy','scope')) or len(style['style_evidence'])>12000:raise ValueError('Invalid style check fields')
    score=None
    path.parent.mkdir(exist_ok=True)
    if route=='/research/score':
        if not any(e['event']=='independent_submitted' for e in events):raise ValueError('Independent review incomplete; save a draft before scoring')
        if s.get('review_enabled') and any(row[k]=='' for row in clean for k in ('summary_mentioned','summary_unfounded')):raise ValueError('Check exposure and additions in all AI drafts before scoring')
        temp=path.with_suffix('.checking.csv');scorepath=path.with_suffix('.checking-score.csv')
        try:
            write_csv(temp,CSV_FIELDS,clean)
            score=calculate(temp,scorepath)[0]
            score['review_mode']='ai_draft_confirmed' if s.get('review_enabled') else 'participant_written'
        finally:
            temp.unlink(missing_ok=True);scorepath.unlink(missing_ok=True)
    rating={'revision':rating['revision']+1,'round':rnd,'rater':rater,'status':'complete' if score else 'draft','rows':clean,'style':style,'score':score,'updated_utc':datetime.now().astimezone().isoformat(),'scoring_version':'0.3.0'}
    history=path.parent/'history';history.mkdir(exist_ok=True)
    if path.exists():
        prior=json.loads(path.read_text(encoding='utf-8'))
        (history/f'{rnd}_{rater}_{prior["revision"]:04d}.json').write_text(json.dumps(prior,ensure_ascii=False,indent=2),encoding='utf-8')
    (history/f'{rnd}_{rater}_{rating["revision"]:04d}.json').write_text(json.dumps(rating,ensure_ascii=False,indent=2),encoding='utf-8')
    temporary=path.with_suffix('.tmp')
    temporary.write_text(json.dumps(rating,ensure_ascii=False,indent=2),encoding='utf-8');os.replace(temporary,path)
    write_csv(path.with_suffix('.csv'),CSV_FIELDS,clean)
    record(s,'research_rating_saved',round=rnd,rater=rater,revision=rating['revision'],status=rating['status'],scoring_version='0.3.0')
    return {'rating':rating}
