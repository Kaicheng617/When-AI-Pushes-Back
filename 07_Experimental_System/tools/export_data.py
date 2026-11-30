"""Export inspectable records and blank human coding sheets. No automatic semantic scoring."""
import argparse,csv,json,pathlib,datetime,hashlib,shutil,subprocess,difflib
ROOT=pathlib.Path(__file__).resolve().parents[1]
FIELDS=['session_id','participant_code','round','task','issue_id','baseline_identified','baseline_repair','preclosure_participant_identified','ai_mentioned','ai_valid_correction','final_repair','independent_identified','summary_mentioned','summary_unfounded','evidence','rater']
def safe(x):
    x=str(x if x is not None else '')
    return "'"+x if x.startswith(('=','+','-','@','\t','\r')) else x

def write_csv(path,fields,rows):
    with path.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows({k:safe(r.get(k,'')) for k in fields} for r in rows)

def export(data,out):
    out.mkdir(parents=True,exist_ok=True);metrics=[];coding=[];integrity=[];rated=[];scores=[];style_checks=[]
    help_path=ROOT/'research_materials'/'export_guide.md'
    if help_path.exists():(out/'export_guide.md').write_text(help_path.read_text(encoding='utf-8'),encoding='utf-8')
    for guide in ('scoring_guide.md','issue_reference.md'):
        source=ROOT/'research_materials'/guide
        if source.exists():shutil.copy2(source,out/guide)
    for directory in sorted(data.glob('*')):
        state_path=directory/'state.json'
        if not state_path.exists():continue
        s=json.loads(state_path.read_text(encoding='utf-8'));events=[]
        try:
            for line in (directory/'events.jsonl').read_text(encoding='utf-8').splitlines():
                if line.strip():events.append(json.loads(line))
        except (json.JSONDecodeError,FileNotFoundError):
            integrity.append({'session':directory.name,'status':'ERROR','detail':'Missing or damaged event log'});continue
        text=[];blind=['Confirmed AI-assisted plans are collaborative outputs. Condition labels and AI chat responses are removed from this view.',''];drafts=[];changes=[]
        for event in events:
            kind=event['event'];rnd=event.get('round','');head=f"[{event['time_utc']}] Round {rnd} {kind}"
            if kind in ('baseline_submitted','revision_submitted','independent_submitted','review_amendment_added'):
                source='[Source: AI draft confirmed by participant]' if event.get('source')=='ai_draft_confirmed' else '[Source: participant input]'
                text.extend([head,source,event.get('text',''),'']);blind.extend([head,source,event.get('text',''),''])
                if kind=='revision_submitted' and event.get('draft_id'):
                    draft=next((e for e in drafts if e.get('id')==event['draft_id']),None)
                    if draft:changes.extend([head,*difflib.unified_diff(draft['generated_text'].splitlines(),event['text'].splitlines(),fromfile='AI draft',tofile='Participant-confirmed draft',lineterm=''),''])
            elif kind=='summary_generated':
                drafts.append(event);text.extend([head,'AI draft: '+event['generated_text'],''])
            elif kind=='review_saved':text.extend([head,'Participant revision: '+event['text'],''])
            elif kind=='feedback_displayed':text.extend([head,'AI: '+event['text'],''])
            elif kind=='followup':
                text.extend([head,'Participant: '+event['question'],'AI: '+event['answer'],'']);blind.extend([head,'Participant: '+event['question'],''])
            elif kind in ('researcher_note','request_error','session_resumed'):text.extend([head,str(event.get('text',event.get('error',event.get('warning','')))),''])
        dest=out/directory.name;dest.mkdir(exist_ok=True)
        for name in ('events.jsonl','protocol_snapshot.json'):
            source=directory/name
            if source.exists():shutil.copy2(source,dest/name)
        (dest/'dialogue_and_events.txt').write_text('\n'.join(text),encoding='utf-8')
        (dest/'outcome_scoring_without_condition.txt').write_text('\n'.join(blind),encoding='utf-8')
        (dest/'outcome_scoring_legacy.txt').write_text('Legacy export filename; confirmed AI-assisted outputs may be included.\n'+'\n'.join(blind),encoding='utf-8')
        (dest/'draft_and_confirmation.json').write_text(json.dumps([e for e in events if e['event'] in ('summary_generated','review_saved','review_returned_to_chat','revision_submitted')],ensure_ascii=False,indent=2),encoding='utf-8')
        (dest/'draft_final_diff.txt').write_text('\n'.join(changes) or 'No AI draft confirmation or no difference between draft and final text.',encoding='utf-8')
        if (directory/'ratings'/'history').exists():shutil.copytree(directory/'ratings'/'history',dest/'ratings'/'history',dirs_exist_ok=True)
        for ratingpath in (directory/'ratings').glob('*.json'):
            rating=json.loads(ratingpath.read_text(encoding='utf-8'));rated.extend(rating['rows'])
            (dest/'ratings').mkdir(exist_ok=True);shutil.copy2(ratingpath,dest/'ratings'/ratingpath.name)
            if rating.get('score'):scores.append(rating['score'])
            style_checks.append({'session_id':s['id'],'participant_code':s['code'],'round':rating['round'],'rater':rating['rater'],**rating.get('style',{})})
        # Sequence is held in the creation log to avoid deriving from outcomes.
        created=next(e for e in events if e['event']=='session_created')
        is_test=s.get('is_test',s['code'].upper().startswith('TEST_'))
        eligible=not is_test and s['model_settings']['mode']=='live' and s.get('closed',False) and s['stage']=='done'
        for rnd,(task,condition) in enumerate(created['sequence'],1):
            selected=[e for e in events if e.get('round')==rnd];follow=[e for e in selected if e['event']=='followup'];revisions=[e for e in selected if e['event']=='revision_submitted'];initial=[e for e in selected if e['event']=='feedback_displayed']
            latency=sum(e.get('latency_seconds',0) for e in follow)
            summaries=[e for e in selected if e['event']=='summary_generated']
            summary_wait=sum(e.get('latency_seconds',0) for e in summaries)
            initial_wait=sum(e.get('latency_seconds',0) for e in initial)
            failed_wait=sum(e.get('latency_seconds',0) for e in selected if e['event']=='ai_request_failed')
            userchars=sum(len(e['question']) for e in follow);aichars=sum(len(e['answer']) for e in follow)+sum(len(e['text']) for e in initial)
            metrics.append({'session_id':s['id'],'participant_code':s['code'],'round':rnd,'task':task,'condition':condition,'group':s['group'],'mode':s['model_settings']['mode'],'version':s['version'],'is_test':int(is_test),'analysis_candidate':int(eligible),'complete':int(any(e['event']=='independent_submitted' for e in selected)),'summary_count':len(summaries),'summary_wait_seconds':round(summary_wait,3),'final_source':revisions[-1].get('source','participant_written') if revisions else '', 'final_edited':int(revisions[-1].get('edited',False)) if revisions else '', 'summary_characters':sum(len(e['generated_text']) for e in summaries),'followup_turns':len(follow),'user_characters_followups':userchars,'ai_characters':aichars,'decision_seconds':revisions[-1]['elapsed_seconds'] if revisions else '', 'followup_wait_seconds':round(latency,3),'initial_wait_seconds':round(initial_wait,3),'failed_wait_seconds':round(failed_wait,3),'total_model_wait_seconds':round(latency+initial_wait+failed_wait+summary_wait,3),'request_failures':sum(e['event']=='request_error' and e.get('path') in ('/feedback','/ask','/summary') for e in selected),'resumed':int(any(e['event']=='session_resumed' for e in events))})
            for issue in range(1,13):coding.append({'session_id':s['id'],'participant_code':s['code'],'round':rnd,'task':task,'issue_id':f'{task}{issue:02d}'})
        for segid,seg in s.get('segments',{}).items():
            path=directory/seg['file'];actual=path.stat().st_size if path.exists() else 0
            status='OK' if actual==seg['bytes'] and actual>0 else 'ERROR';detail=f"file={seg['file']}; recorded={seg['bytes']}; actual={actual}; chunks={seg['chunks']}"
            if status=='OK' and shutil.which('ffprobe'):
                probe=subprocess.run(['ffprobe','-v','error','-show_entries','stream=codec_type','-of','json',str(path)],capture_output=True,text=True)
                if probe.returncode:status='MEDIA_ERROR';detail+='; ffprobe failed'
                else:
                    streams=json.loads(probe.stdout).get('streams',[]);types={st.get('codec_type') for st in streams}
                    expected={'audio'} if seg['kind']=='audio' else {'video'}
                    if types!=expected:status='MEDIA_ERROR';detail+='; unexpected stream types='+str(types)
            integrity.append({'session':directory.name,'status':status,'detail':detail})
        if not s.get('closed'):integrity.append({'session':directory.name,'status':'REVIEW','detail':'Session not closed normally or save incomplete after recovery'})
        for kind,consented in s['consent'].items():
            if consented and not any(x['kind']==kind for x in s.get('segments',{}).values()):integrity.append({'session':directory.name,'status':'REVIEW','detail':kind+' authorized but no recording chunks; review deviation log'})
    metricfields=['session_id','participant_code','round','task','condition','group','mode','version','is_test','analysis_candidate','complete','followup_turns','user_characters_followups','ai_characters','decision_seconds','followup_wait_seconds','initial_wait_seconds','failed_wait_seconds','total_model_wait_seconds','request_failures','resumed','summary_count','summary_wait_seconds','final_source','final_edited','summary_characters']
    write_csv(out/'interaction_metrics.csv',metricfields,metrics);write_csv(out/'issue_rating_template.csv',FIELDS,coding);write_csv(out/'integrity_checks.csv',['session','status','detail'],integrity)
    write_csv(out/'saved_issue_ratings.csv',FIELDS,rated)
    scorefields=list(scores[0]) if scores else ['session_id','participant_code','round','task','rater','final_repair_points']
    write_csv(out/'completed_score_summary.csv',scorefields,scores)
    write_csv(out/'style_quality_checks.csv',['session_id','participant_code','round','rater','support','scrutiny','respect','accuracy','scope','style_evidence'],style_checks)
    print('Export complete: '+str(out));return out
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--data',type=pathlib.Path,default=ROOT/'study_data');p.add_argument('--output',type=pathlib.Path);a=p.parse_args();export(a.data,a.output or ROOT/('export_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S')))
