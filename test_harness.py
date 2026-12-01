import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlparse

import harness
import job_store


class HarnessTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.old_db = job_store.DB_PATH
        job_store.DB_PATH = Path(self.temp.name) / 'jobs.sqlite'
        job_store.init_db()

    def tearDown(self):
        job_store.DB_PATH = self.old_db
        self.temp.cleanup()

    def analyze(self, reviews, internal_id_in_evidence=False):
        article = '시는 버스 요금 인상을 검토하고 있다.'
        def issue(number):
            return {'id': f'I{number}', 'question': f'쟁점 {number} 질문', 'positions': [
                {'id': side, 'candidate_claim': f'{side} 주장', 'actor_to_find': side,
                 'searches': [{'purpose': purpose, 'query': f'I{number}_{side}_{purpose}'}
                              for purpose in ('news', 'primary')]}
                for side in ('A', 'B')]}
        plan = {'title': '버스 요금', 'summary': '요금 논란', 'issues': [issue(1), issue(2)]}
        job, _ = job_store.create_job({'url': '', 'text': article}, 'test-harness')
        job_store.claim_next()
        def fake_request(url, payload, key):
            if url.endswith('/search'):
                issue_id, side, _ = payload['query'].split('_')
                name = f'{issue_id}-{side}'
                return {'results': [{'url': f'https://{name.lower()}.example/report',
                                     'title': name, 'content': f'{name} 문서의 확인 가능한 근거 구절입니다.'}]}
            return {'results': [{'url': url, 'raw_content': f'{urlparse(url).hostname.split(".")[0].upper()} 문서의 확인 가능한 근거 구절입니다.'}
                                for url in payload['urls']]}
        def fake_call(prompt, data, key, **kwargs):
            if prompt == harness.PLAN:
                return plan
            if prompt == harness.DRAFT:
                issue_id = data['plan']['issues'][0]['id']
                views = []
                for side in ('A', 'B'):
                    doc = next(d for d in data['documents'] if d['title'] == f'{issue_id}-{side}')
                    evidence = 'D1234ABCD 문서 근거' if internal_id_in_evidence and side == 'A' else f'{side} 근거'
                    views.append({'issue_id': issue_id, 'position_id': side, 'actor': side,
                                  'claim': f'{side} 주장', 'evidence': evidence,
                                  'supporting_sources': [{'document_id': doc['id'], 'quote': doc['text']}]})
                return {'issues': [{'id': issue_id, 'perspectives': views}]}
            self.assertEqual(prompt, harness.REVIEW)
            self.assertIn('question', data['issue'])
            self.assertIn('positions', data['issue'])
            return reviews[data['issue']['id']]
        with patch.dict('os.environ', {'EXAONE_API_KEY': 'test', 'TAVILY_API_KEY': 'test'}), \
             patch('harness.server._post_json', side_effect=fake_request), \
             patch('harness.call', side_effect=fake_call):
            harness.run(job['id'])
        return job_store.get_job(job['id'])['result']

    def test_supported_opposing_positions_are_linked_to_their_documents(self):
        review = {'checks': [{'index': 0, 'verdict': 'supported'}, {'index': 1, 'verdict': 'supported'}],
                  'comparison': 'different'}
        result = self.analyze({'I1': review, 'I2': review})
        self.assertEqual(len(result['issues']), 2)
        self.assertEqual([len(view['sourceIds']) for issue in result['issues']
                          for view in issue['perspectives']], [1, 1, 1, 1])
        self.assertEqual(len(result['evidence']), 4)
        self.assertTrue(all(e['documentId'] in {s['id'] for s in result['sources']} for e in result['evidence']))

    def test_unrelated_or_missing_comparison_does_not_present_second_position(self):
        checks = [{'index': 0, 'verdict': 'supported'}, {'index': 1, 'verdict': 'supported'}]
        result = self.analyze({'I1': {'checks': checks, 'comparison': 'unrelated'}, 'I2': {'checks': checks}})
        for issue in result['issues']:
            self.assertTrue(issue['perspectives'][0]['sourceIds'])
            self.assertEqual(issue['perspectives'][1]['sourceIds'], [])
            self.assertIsNotNone(issue['note'])
        self.assertEqual(len(result['evidence']), 2)

    def test_out_of_range_and_duplicate_review_indexes_cannot_approve_another_item(self):
        result = self.analyze({
            'I1': {'checks': [{'index': 0, 'verdict': 'supported'}, {'index': 2, 'verdict': 'supported'}], 'comparison': 'different'},
            'I2': {'checks': [{'index': 0, 'verdict': 'supported'}, {'index': 0, 'verdict': 'mismatched'},
                              {'index': 1, 'verdict': 'supported'}], 'comparison': 'different'}})
        self.assertTrue(result['issues'][0]['perspectives'][0]['sourceIds'])
        self.assertEqual(result['issues'][0]['perspectives'][1]['sourceIds'], [])
        self.assertEqual(result['issues'][1]['perspectives'][0]['sourceIds'], [])
        self.assertTrue(result['issues'][1]['perspectives'][1]['sourceIds'])
        self.assertEqual(len(result['evidence']), 2)

    def test_internal_document_id_in_evidence_is_not_shown(self):
        review = {'checks': [{'index': 0, 'verdict': 'supported'}], 'comparison': 'insufficient'}
        result = self.analyze({'I1': review, 'I2': review}, internal_id_in_evidence=True)
        self.assertTrue(all(issue['perspectives'][0]['sourceIds'] == [] for issue in result['issues']))
        self.assertTrue(all(issue['perspectives'][1]['sourceIds'] for issue in result['issues']))


if __name__ == '__main__':
    unittest.main()
