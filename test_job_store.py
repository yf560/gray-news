import tempfile, unittest
from pathlib import Path
import job_store as store
class JobStoreTests(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory(); self.old=store.DB_PATH; store.DB_PATH=Path(self.temp.name)/'test.sqlite'; store.init_db()
 def tearDown(self): store.DB_PATH=self.old; self.temp.cleanup()
 def test_submit_resume(self):
  j,_=store.create_job({'text':'article'},'same'); d,c=store.create_job({'text':'article'},'same'); self.assertFalse(c); self.assertEqual(j['id'],d['id'])
  store.claim_next(); store.checkpoint(j['id'],'plan',{'issues':[]}); self.assertEqual(store.saved_stage(j['id'],'plan'),{'issues':[]})
  store.init_db(); self.assertEqual(store.get_job(j['id'])['status'],'interrupted'); self.assertEqual(store.resume(j['id']),'queued')
 def test_cancel(self):
  j,_=store.create_job({'text':'article'},'hash'); store.claim_next(); self.assertEqual(store.delete_job(j['id']),'conflict')
  store.request_cancel(j['id'])
  with self.assertRaises(InterruptedError): store.checkpoint(j['id'],'plan',{})
  store.finish_cancel(j['id']); self.assertEqual(store.delete_job(j['id']),'deleted')
 def test_cancel_races_with_finish_or_failure(self):
  for action in ('finish','fail'):
   with self.subTest(action=action):
    j,_=store.create_job({'text':action},action); store.claim_next(); store.request_cancel(j['id'])
    if action=='finish': store.finish(j['id'],{'title':'result'})
    else: store.fail(j['id'],'TIMEOUT','timeout',True)
    result=store.get_job(j['id'])
    self.assertEqual(result['status'],'cancelled'); self.assertIsNone(result['result']); self.assertIsNone(result['error_message'])
 def test_cancel_survives_restart_and_blocks_next_stage(self):
  j,_=store.create_job({'text':'article'},'restart'); store.claim_next(); store.request_cancel(j['id'])
  self.assertEqual(next(item for item in store.list_jobs() if item['id']==j['id'])['cancel_requested'],1)
  with self.assertRaises(InterruptedError): store.set_stage(j['id'],'search:1/8')
  store.init_db(); self.assertEqual(store.get_job(j['id'])['status'],'cancelled')
 def test_internal_checkpoint_keeps_visible_stage_and_can_resume(self):
  j,_=store.create_job({'text':'article'},'progress'); store.claim_next(); store.set_stage(j['id'],'search:1/8')
  store.checkpoint(j['id'],'v3_search_1',{'queryId':'A'})
  self.assertEqual(store.get_job(j['id'])['stage'],'search:1/8')
  store.init_db(); self.assertEqual(store.resume(j['id']),'queued'); store.claim_next()
  self.assertEqual(store.saved_stage(j['id'],'v3_search_1'),{'queryId':'A'})
  store.finish(j['id'],{'title':'result'}); self.assertEqual(store.get_job(j['id'])['status'],'completed')
if __name__=='__main__': unittest.main()
