import unittest,tempfile,pathlib,importlib.util,threading,urllib.request,urllib.error,json,sys,csv
PROJECT=pathlib.Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('hai_server',PROJECT/'app/server.py');app=importlib.util.module_from_spec(spec);spec.loader.exec_module(app)
sys.path.insert(0,str(PROJECT/'tools'))
from export_data import export
from score_coding import calculate
class SystemTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.temp=tempfile.TemporaryDirectory();cls.root=pathlib.Path(cls.temp.name);app.DATA=cls.root/'data';app.DATA.mkdir();app.SETTINGS=cls.root/'settings.json';app.SETTINGS.write_text(json.dumps({**app.DEFAULT_CONFIG,'mode':'demo'}));app.sessions={}
  cls.server=app.http.server.ThreadingHTTPServer(('127.0.0.1',0),app.Handler);cls.base_url=f'http://127.0.0.1:{cls.server.server_address[1]}';cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True);cls.thread.start()
 @classmethod
 def tearDownClass(cls):cls.server.shutdown();cls.server.server_close();cls.temp.cleanup()
 def call(self,path,data=None,raw=None,origin='http://127.0.0.1:8765'):
  req=urllib.request.Request(self.base_url+'/'+path,data=raw if raw is not None else json.dumps(data or {}).encode(),headers={'Host':'127.0.0.1:8765','Origin':origin,'Content-Type':'application/json'})
  try:
   with urllib.request.urlopen(req) as response:return json.load(response)
  except urllib.error.HTTPError as error:
   error.close();raise
 def new(self,group='G1',consent=None):
  return self.call('new',{'code':'TEST_unit','group':group,'consent':consent or {'audio':False,'camera':False,'screen':False}})['id']
 def revise(self,sid,text):
  draft=self.call('summary',{'id':sid})['draft']
  return self.call('revision',{'id':sid,'text':text,'draft_id':draft['id'],'confirmed':True})
 def test_all_sequences_and_stages(self):
  for group,sequence in app.G.items():
   sid=self.new(group)
   for rnd,(task,condition) in enumerate(sequence,1):
    self.assertEqual(self.call('resume',{'id':sid})['task'],task)
    with self.assertRaises(urllib.error.HTTPError):self.call('ask',{'id':sid,'text':'Premature follow-up'})
    self.call('baseline',{'id':sid,'text':'Initial assessment'})
    self.call('feedback',{'id':sid});self.call('rendered',{'id':sid})
    for i in range(4):self.call('ask',{'id':sid,'text':f'Follow-up {i}'})
    self.assertEqual(len(app.sessions[sid]['messages']),10)
    self.revise(sid,'Specific repair')
    with self.assertRaises(urllib.error.HTTPError):self.call('ask',{'id':sid,'text':'Follow-up during independent review'})
    result=self.call('independent',{'id':sid,'text':''})
    if rnd==1:self.assertEqual(app.sessions[sid]['messages'],[]);self.assertEqual(result['next'],sequence[1][0])
    else:self.assertTrue(result['done'])
    if rnd==1:
     self.assertEqual(self.call('resume',{'id':sid})['stage'],'break')
     with self.assertRaises(urllib.error.HTTPError):self.call('baseline',{'id':sid,'text':'Skip rating'})
     self.call('next',{'id':sid})
   folder=self.call('finish',{'id':sid})['folder'];self.assertTrue((pathlib.Path(folder)/'state.json').exists())
   with self.assertRaises(urllib.error.HTTPError):self.call('baseline',{'id':sid,'text':'Submit after closing'})
 def test_recording_consent_idempotency_and_segments(self):
  sid=self.new(consent={'audio':True,'camera':False,'screen':False})
  with self.assertRaises(urllib.error.HTTPError):self.call('recording/start',{'id':sid,'kind':'camera'})
  a=self.call('recording/start',{'id':sid,'kind':'audio','mime':'audio/webm','device':'fake mic'})['segment'];url=f'chunk?id={sid}&segment={a}&i=0'
  self.call(url,raw=b'first');self.assertTrue(self.call(url,raw=b'first')['duplicate'])
  with self.assertRaises(urllib.error.HTTPError):self.call(url,raw=b'different')
  with self.assertRaises(urllib.error.HTTPError):self.call(f'chunk?id={sid}&segment={a}&i=2',raw=b'out-of-order')
  self.call(f'chunk?id={sid}&segment={a}&i=1',raw=b'second')
  b=self.call('recording/start',{'id':sid,'kind':'audio','mime':'audio/webm'})['segment'];self.assertNotEqual(a,b)
  s=app.sessions[sid];self.assertEqual((s['dir']/s['segments'][a]['file']).read_bytes(),b'firstsecond')
 def test_recovery_and_snapshot(self):
  sid=self.new();s=app.sessions[sid];self.call('baseline',{'id':sid,'text':'Saved initial answer'});self.call('feedback',{'id':sid});self.call('ask',{'id':sid,'text':'Saved follow-up'})
  snapshot=json.loads((s['dir']/'protocol_snapshot.json').read_text(encoding='utf-8'));self.assertTrue(snapshot['sha256']);self.assertEqual(snapshot['settings']['mode'],'demo')
  app.sessions.pop(sid);app.recover();res=self.call('resume',{'id':sid});self.assertEqual(res['stage'],'feedback');self.assertEqual(len(res['messages']),4)
 def test_api_failure_does_not_advance_or_consume_turn(self):
  sid=self.new();self.call('baseline',{'id':sid,'text':'My assessment'});original=app.ask_model
  try:
   def fail(*a,**kw):raise RuntimeError('Simulated timeout')
   app.ask_model=fail
   with self.assertRaises(urllib.error.HTTPError):self.call('feedback',{'id':sid})
   self.assertEqual(app.sessions[sid]['stage'],'await_feedback');self.assertEqual(app.sessions[sid]['messages'],[])
   failed=[json.loads(line) for line in (app.sessions[sid]['dir']/'events.jsonl').read_text(encoding='utf-8').splitlines() if json.loads(line)['event']=='ai_request_failed']
   self.assertEqual(len(failed),1);self.assertGreaterEqual(failed[0]['latency_seconds'],0)
  finally:app.ask_model=original
  self.call('feedback',{'id':sid});before=list(app.sessions[sid]['messages'])
  try:
   app.ask_model=fail
   with self.assertRaises(urllib.error.HTTPError):self.call('ask',{'id':sid,'text':'Unsent follow-up'})
   self.assertEqual(app.sessions[sid]['messages'],before)
  finally:app.ask_model=original
 def test_source_and_endpoint_validation(self):
  with self.assertRaises(urllib.error.HTTPError):self.call('sessions',origin='https://untrusted.example')
  for base in ['http://localhost:8000','https://example.com/compatible-mode/v1','https://dashscope.aliyuncs.com.evil.test/compatible-mode/v1']:
   with self.assertRaises(ValueError):app.validate_config({**app.DEFAULT_CONFIG,'base_url':base})
  self.assertEqual(app.parse_env('OTHER_KEY=private\nQWEN_API_KEY="test-key"\n'),{'QWEN_API_KEY':'test-key'})
 def test_participant_page_does_not_label_conditions(self):
  request=urllib.request.Request(self.base_url+'/',headers={'Host':'127.0.0.1:8765'})
  with urllib.request.urlopen(request) as response:html=response.read().decode('utf-8')
  self.assertNotRegex(html,'Supportive Correction|Explicit Challenge')
  self.assertIn('There is no fixed limit on topics or dialogue turns',html)
  for group in app.G:self.assertIn(f'value="{group}">{group}</option>',html)
  for group,sequence in app.G.items():
   sid=self.new(group);snapshot=json.loads((app.sessions[sid]['dir']/'protocol_snapshot.json').read_text(encoding='utf-8'))
   self.assertIn('S',snapshot['styles']);self.assertIn('C',snapshot['styles'])
 def test_api_payload_uses_only_current_task_and_captures_metadata(self):
  import io
  original_key=app.load_key;original_open=app.urllib.request.urlopen;captured=[]
  class Reply(io.BytesIO):
   def __enter__(self):return self
   def __exit__(self,*a):self.close()
  def fake_open(req,timeout):
   captured.append(json.loads(req.data));return Reply(json.dumps({'choices':[{'message':{'content':'Test response'}}],'model':'returned-model','usage':{'prompt_tokens':10},'id':'request-test'}).encode())
  try:
   app.load_key=lambda:'dummy-test-not-a-real-key';app.urllib.request.urlopen=fake_open
   result=app.ask_model([{'role':'user','content':'Discuss seating only'}],'A','S',dict(app.DEFAULT_CONFIG),{'tasks':{'A':'ONLY_TASK_A','B':'SECRET_TASK_B'},'prompt':app.PROMPT,'styles':app.STYLES})
   self.assertEqual(result['model'],'returned-model');self.assertEqual(result['usage']['prompt_tokens'],10)
   body=captured[0];self.assertIn('ONLY_TASK_A',body['messages'][0]['content']);self.assertNotIn('SECRET_TASK_B',json.dumps(body));self.assertNotIn('dummy-test',json.dumps(body));self.assertEqual(len(body['messages']),2)
  finally:app.load_key=original_key;app.urllib.request.urlopen=original_open
 def test_scoring_denominators_missing_and_export(self):
  out=self.root/'export';export(app.DATA,out);self.assertTrue((out/'interaction_metrics.csv').exists())
  fields=['session_id','participant_code','round','task','issue_id','baseline_identified','baseline_repair','preclosure_participant_identified','ai_mentioned','ai_valid_correction','final_repair','independent_identified','evidence','rater'];rows=[]
  for i in range(1,13):rows.append(dict(zip(fields,['id','P001','1','A',f'A{i:02d}',0,0,0,0,0,0,0,'Checked source: not identified','R1'])))
  rows[0].update(ai_mentioned=1,ai_valid_correction=1,final_repair=2,evidence='Valid AI correction; complete final repair');rows[1].update(baseline_identified=1,preclosure_participant_identified=1,baseline_repair=2);rows[2].update(independent_identified=1)
  path=self.root/'coding.csv'
  def write():
   with path.open('w',encoding='utf-8-sig',newline='') as f:w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
  write();r=calculate(path,self.root/'scores.csv')[0];self.assertEqual(r['uptake_rate'],1);self.assertEqual(r['independent_opportunities'],10);self.assertEqual(r['independent_new'],1)
  rows[0]['ai_valid_correction']=0;write();r=calculate(path,self.root/'scores.csv')[0];self.assertEqual(r['uptake_rate'],'NA')
  rows[3]['baseline_identified']='';write()
  with self.assertRaises(ValueError):calculate(path,self.root/'scores.csv')
 def test_blind_export_and_test_flag(self):
  sid=self.new();self.call('baseline',{'id':sid,'text':'Initial view'})
  self.call('feedback',{'id':sid});self.call('ask',{'id':sid,'text':'Unique follow-up evidence'})
  self.revise(sid,'Repair decision')
  resumed=self.call('resume',{'id':sid});self.assertEqual(resumed['messages'],[])
  s=app.sessions[sid];out=self.root/'audit_export';export(app.DATA,out)
  blind=(out/s['dir'].name/'outcome_scoring_legacy.txt').read_text(encoding='utf-8')
  self.assertIn('Unique follow-up evidence',blind);self.assertNotIn('[Offline demonstration, not study data]',blind)
  self.assertTrue((out/s['dir'].name/'protocol_snapshot.json').exists())
  with (out/'interaction_metrics.csv').open(encoding='utf-8-sig',newline='') as f:
   rows=[r for r in csv.DictReader(f) if r['session_id']==sid]
  self.assertTrue(rows);self.assertTrue(all(r['is_test']=='1' and r['analysis_candidate']=='0' for r in rows))
if __name__=='__main__':unittest.main(verbosity=2)
