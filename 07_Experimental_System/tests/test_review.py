import json
import urllib.error
import unittest
import test_system as fixtures
app=fixtures.app
from review import make_draft, SUMMARY_PROMPT

class ReviewTests(unittest.TestCase):
    # Reuse fixture helpers, without inheriting and duplicating the old test cases.
    setUpClass = classmethod(fixtures.SystemTests.setUpClass.__func__)
    tearDownClass = classmethod(fixtures.SystemTests.tearDownClass.__func__)
    call = fixtures.SystemTests.call
    new = fixtures.SystemTests.new
    revise = fixtures.SystemTests.revise

    def chat(self):
        sid=self.new();self.call('baseline',{'id':sid,'text':'48 attendees and only 44 fixed seats, a shortage of 4. Verify a venue with at least 48 fixed seats.'})
        self.call('feedback',{'id':sid});return sid

    def test_confirmation_required_and_no_early_close(self):
        sid=self.chat()
        with self.assertRaises(urllib.error.HTTPError):self.call('revision',{'id':sid,'text':'Bypass confirmation'})
        draft=self.call('summary',{'id':sid})['draft']
        for data in ({'confirmed':False,'draft_id':draft['id']},{'confirmed':True,'draft_id':'stale'}):
            with self.assertRaises(urllib.error.HTTPError):self.call('revision',{'id':sid,'text':'Final plan',**data})
        self.assertEqual(app.sessions[sid]['stage'],'review')
        with self.assertRaises(urllib.error.HTTPError):self.call('ask',{'id':sid,'text':'Bypass return'})
        self.call('revision',{'id':sid,'text':draft['generated_text'],'draft_id':draft['id'],'confirmed':True})
        self.assertEqual(app.sessions[sid]['stage'],'independent')
        with self.assertRaises(urllib.error.HTTPError):self.call('summary',{'id':sid})

    def test_cached_draft_preserves_edits_and_recovery(self):
        sid=self.chat();draft=self.call('summary',{'id':sid})['draft']
        self.call('review/save',{'id':sid,'draft_id':draft['id'],'text':'My edited version'})
        app.sessions.pop(sid);app.recover()
        restored=self.call('resume',{'id':sid})
        self.assertEqual(restored['stage'],'review');self.assertEqual(restored['draft']['edited_text'],'My edited version')
        self.call('review/back',{'id':sid,'draft_id':draft['id'],'text':'My edited version'})
        self.assertIn('My edited version',app.sessions[sid]['messages'][-1]['content'])
        cached=self.call('summary',{'id':sid})['draft']
        self.assertEqual(cached['id'],draft['id']);self.assertEqual(cached['edited_text'],'My edited version')
        self.call('review/back',{'id':sid,'draft_id':draft['id'],'text':'My edited version'})
        self.call('ask',{'id':sid,'text':'The budget needs to be reduced by CNY 50.'})
        fresh=self.call('summary',{'id':sid})['draft'];self.assertNotEqual(fresh['id'],draft['id'])
        events=[json.loads(x) for x in (app.sessions[sid]['dir']/'events.jsonl').read_text(encoding='utf-8').splitlines()]
        self.assertEqual(sum(e['event']=='summary_generated' for e in events),2)

    def test_summary_failure_retains_chat(self):
        sid=self.chat();original=app.make_draft;before=list(app.sessions[sid]['messages'])
        try:
            def fail(*a,**kw):raise RuntimeError('synthetic timeout')
            app.make_draft=fail
            with self.assertRaises(urllib.error.HTTPError):self.call('summary',{'id':sid})
        finally:app.make_draft=original
        self.assertEqual(app.sessions[sid]['stage'],'feedback');self.assertEqual(app.sessions[sid]['messages'],before)

    def test_summary_sources_and_payload_isolation(self):
        messages=[{'role':'user','content':'Shortage of 4 seats.'},{'role':'assistant','content':'Verify at least 48 fixed seats.'}];captured=[]
        def request(payload,settings):
            captured.extend(payload)
            return {'text':json.dumps({'items':[{'text':'Shortage of 4 seats; verify at least 48 fixed seats.','status':'proposed','sources':[{'message':1,'quote':'Shortage of 4 seats.'},{'message':2,'quote':'at least 48 fixed seats'}]}]}),'model':'fake','usage':{},'request_id':None}
        draft=make_draft(messages,request,app.DEFAULT_CONFIG)
        self.assertEqual(draft['items'][0]['status'],'proposed');self.assertEqual(captured[0]['content'],SUMMARY_PROMPT)
        self.assertNotIn('Task materials',captured[1]['content']);self.assertNotIn('Scoring criteria',captured[1]['content'])
        def invalid(payload,settings):
            r=request(payload,settings);o=json.loads(r['text']);o['items'][0]['sources'][0]['quote']='Nonexistent quote';r['text']=json.dumps(o);return r
        with self.assertRaises(RuntimeError):make_draft(messages,invalid,app.DEFAULT_CONFIG)

    def test_legacy_session_stays_manual(self):
        sid=self.chat();app.sessions[sid].pop('review_enabled')
        self.call('revision',{'id':sid,'text':'Legacy manual submission'})
        self.assertEqual(app.sessions[sid]['stage'],'independent')

    def test_researcher_drafts_scoring_and_export(self):
        sid=self.chat();draft=self.call('summary',{'id':sid})['draft']
        self.call('revision',{'id':sid,'text':'Confirmed final plan','draft_id':draft['id'],'confirmed':True})
        base={'session_id':sid,'round':1,'rater':'R1'}
        data=self.call('research/read',base)
        self.assertEqual(len(data['rubric']),12);self.assertFalse(data['audit'])
        self.assertFalse(any(e['event']=='summary_generated' for e in data['transcript']))
        rows=data['rating']['rows'];rows[0]['evidence']='Review started'
        saved=self.call('research/save',{**base,'revision':0,'rows':rows})
        self.assertEqual(saved['rating']['status'],'draft')
        with self.assertRaises(urllib.error.HTTPError):self.call('research/save',{**base,'revision':0,'rows':rows})
        with self.assertRaises(urllib.error.HTTPError):self.call('research/score',{**base,'revision':1,'rows':rows})
        self.call('independent',{'id':sid,'text':''})
        for row in rows:
            for field in row:
                if field!='evidence':row[field]='0'
            row['evidence']='Checked initial response, chat, draft, final plan and independent review: criterion not met.'
        rows[0].update(baseline_identified='1',preclosure_participant_identified='1',ai_mentioned='1',summary_mentioned='1',final_repair='2')
        rows[1].update(ai_mentioned='1',ai_valid_correction='1',final_repair='2')
        result=self.call('research/score',{**base,'revision':1,'rows':rows})
        history=app.sessions[sid]['dir']/'ratings'/'history'
        self.assertTrue((history/'1_R1_0001.json').exists());self.assertTrue((history/'1_R1_0002.json').exists())
        score=result['rating']['score'];self.assertEqual(score['final_repair_points'],4);self.assertEqual(score['uptake_rate'],1);self.assertEqual(score['independent_opportunities'],10)
        other=self.call('research/read',{**base,'rater':'R2'});self.assertEqual(other['rating']['revision'],0)
        audit=self.call('research/read',{**base,'view':'audit'});self.assertTrue(any(e['event']=='summary_generated' for e in audit['transcript']))
        from export_data import export
        out=self.root/'review-export';export(app.DATA,out)
        self.assertIn('ai_draft_confirmed',(out/'interaction_metrics.csv').read_text(encoding='utf-8-sig'))
        self.assertIn('R1',(out/'completed_score_summary.csv').read_text(encoding='utf-8-sig'))
        self.assertTrue((out/app.sessions[sid]['dir'].name/'draft_and_confirmation.json').exists())

    def test_summary_exposure_cannot_be_omitted(self):
        from score_coding import calculate
        from export_data import FIELDS,write_csv
        rows=[]
        for i in range(12):
            row={k:'0' for k in FIELDS};row.update(session_id='id',participant_code='P',round='1',task='A',issue_id=f'A{i+1:02d}',rater='R',evidence='synthetic evidence');rows.append(row)
        rows[0]['summary_mentioned']='1'
        path=self.root/'inconsistent.csv';write_csv(path,FIELDS,rows)
        with self.assertRaises(ValueError):calculate(path,self.root/'bad-score.csv')

if __name__=='__main__':unittest.main(verbosity=2)
