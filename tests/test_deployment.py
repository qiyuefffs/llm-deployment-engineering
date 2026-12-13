"""Offline checks for the teaching data, stream handling and KV calculations."""
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

BOOK = Path(__file__).resolve().parents[1] / 'docs/01-deployment-foundations'
LAB = BOOK / 'practice/first-service'
CURRENT = LAB / 'results/2026-12-13-windows-cpu'
OLD = LAB / 'results/2026-10-18-windows-cpu'
sys.path[:0] = [str(LAB), str(BOOK / 'examples')]

from acceptance import correct_answer, protocol_ok, summarize, verdict
from kv_budget import estimate
from output_study import exact_list
from review import review, review_study
from run_exercise import stream_request


class EvidenceTests(unittest.TestCase):
    def test_public_records(self):
        for directory, hits, recorded in [(OLD, 0, False), (CURRENT, 1, True)]:
            with self.subTest(directory=directory):
                result = review(directory, 200, 800)
                self.assertEqual(result['failed_tasks'], ['arithmetic'])
                self.assertFalse(result['acceptance']['exercise_passed'])
                self.assertEqual(result['malformed_status'], 500)
                self.assertIs(result['stream_terminator_recorded'], recorded)
                self.assertEqual([g['length_stops'] for g in result['groups']], [4, 4])
                self.assertEqual([g['latency_hits'] for g in result['groups']], [4, hits])

    def test_relaxing_latency_does_not_fix_quality(self):
        result = review(CURRENT, 250, 800)
        self.assertEqual(result['groups'][1]['latency_hits'], 4)
        self.assertFalse(result['acceptance']['exercise_passed'])

    def test_strict_exit_code(self):
        proc = subprocess.run([sys.executable, str(LAB / 'review.py'), '--strict'],
                              capture_output=True, cwd=BOOK)
        self.assertEqual(proc.returncode, 2)
        self.assertFalse(json.loads(proc.stdout)['acceptance']['exercise_passed'])

    def test_corrupt_evidence(self):
        with tempfile.TemporaryDirectory() as folder:
            directory = Path(folder) / 'copy'
            shutil.copytree(CURRENT, directory)
            for name, old, new in [('requests.jsonl', 'c1-r1', 'c1-r0'),
                                   ('requests.jsonl', '"done": true', '"done": false'),
                                   ('http-summary.json', '"generated_tokens": 128', '"generated_tokens": 129'),
                                   ('acceptance.json', '"exercise_passed": false', '"exercise_passed": true')]:
                with self.subTest(name=name, mutation=old):
                    path = directory / name
                    text = path.read_text(encoding='utf-8')
                    self.assertIn(old, text)
                    path.write_text(text.replace(old, new, 1), encoding='utf-8')
                    with self.assertRaises(ValueError):
                        review(directory, 200, 800)
                    path.write_text(text, encoding='utf-8')

    def test_bool_is_not_an_integer(self):
        def passed(text, reason='stop'):
            answer = {'choices': [{'message': {'content': text}, 'finish_reason': reason}]}
            return correct_answer(answer, {'ready': True})
        self.assertTrue(passed('{"ready":true}'))
        self.assertFalse(passed('{"ready":1}'))
        self.assertFalse(passed('{"ready":true}', 'length'))
        self.assertFalse(passed('{"ready":'))

    def test_negative_probe_needs_recovery(self):
        self.assertTrue(protocol_ok({'status': 400, 'health_after': {'status': 'ok'}}))
        self.assertFalse(protocol_ok({'status': 400, 'health_after': {'status': 'loading'}}))
        self.assertFalse(protocol_ok({'status': 500, 'health_after': {'status': 'ok'}}))

    def test_empty_engine_result_vetoes_release(self):
        groups = [dict(concurrency=c, requests=4, successes=4) for c in (1, 2)]
        invalid = dict(status=400, health_after=dict(status='ok'))
        functional = [dict(passed=True)] * 3
        self.assertFalse(verdict(functional, invalid, groups, [])['exercise_passed'])
        bench = [dict(n_prompt=p, n_gen=g, avg_ts=1.0) for p, g in [(64, 0), (0, 32)]]
        self.assertTrue(verdict(functional, invalid, groups, bench)['exercise_passed'])


class PairedStudyTests(unittest.TestCase):
    directory = LAB / 'results/2026-12-13-output-study'

    def test_published_experiment(self):
        report = review(self.directory, 200, 800)
        self.assertFalse(report['acceptance']['exercise_passed'])
        study = report['study']
        self.assertEqual(study['reference_tokens'], 80)
        for group in study['groups']:
            self.assertEqual(group['streams'], 4)
            short = group['max_tokens'] == 32
            self.assertEqual(group['length_stops'], 4 if short else 0)
            self.assertEqual(group['correct_lists'], 0 if short else 2)
        self.assertEqual(study['without_prefix']['correct_lists'], 0)
        self.assertEqual(study['plain'], [False] * 4)
        self.assertEqual(study['explicit'], [True] * 4)

    def test_reference_and_prompt_pairing(self):
        data = json.loads((self.directory / 'output-study.json').read_text(encoding='utf-8'))
        requests = [json.loads(line) for line in
                    (self.directory / 'requests.jsonl').read_text(encoding='utf-8').splitlines()]
        pieces = data['reference_tokens'][:32]
        self.assertEqual(''.join(p['piece'] for p in pieces), data['groups'][0]['rows'][0]['content'])
        data['groups'][1]['rows'][0]['prompt'] += 'extra label'
        with self.assertRaisesRegex(ValueError, 'Mismatched prompt'):
            review_study(data, requests)

    def test_shape_and_order(self):
        self.assertTrue(exact_list('1, 2, 3', 1, 3))
        for text in ('1,3', '1,2,2,3', '1,3,2', 'Here: 1,2,3', '1,2,3,', '1，2，3'):
            with self.subTest(text=text):
                self.assertFalse(exact_list(text, 1, 3))

class StreamTests(unittest.TestCase):
    def request(self, done=True, reason='stop', count=1, content='hello'):
        event = {'choices': [{'delta': {'content': content}, 'finish_reason': reason}],
                 'usage': {'completion_tokens': count}}
        data = 'data:' + json.dumps(event) + '\n\n'
        if done:
            data += 'data: [DONE]\n\n'
        with patch('run_exercise.urllib.request.urlopen', return_value=io.BytesIO(data.encode())):
            return stream_request('http://127.0.0.1', ('test', 'short'))

    def test_stop_and_length(self):
        self.assertIsNone(self.request()['tpot_s'])
        row = self.request(reason='length')
        summary = summarize(1, [row, self.request(done=False)], 10)
        self.assertEqual(summary['length_stops'], 1)
        self.assertEqual(summary['failures'], 1)
        self.assertEqual(summary['output_token_per_s'], 0.1)

    def test_missing_fields(self):
        for options in [dict(done=False), dict(reason=None), dict(count=0), dict(content='')]:
            with self.subTest(options=options):
                self.assertFalse(self.request(**options)['success'])


class CapacityTests(unittest.TestCase):
    def test_measured_case(self):
        result = estimate(layers=28, kv_heads=8, head_dim=128, tokens=1024, sequences=2)
        self.assertEqual(result['kv_mib'], 224)
        log = (CURRENT / 'server.log').read_text(encoding='utf-8')
        self.assertIn(f"CPU KV buffer size =   {result['kv_mib']:.2f} MiB", log)

    def test_alignment_and_budget(self):
        result = estimate(layers=28, kv_heads=8, head_dim=128, tokens=1025,
                          sequences=2, block_size=16, budget_mib=224)
        self.assertEqual(result['kv_mib'], 227.5)
        self.assertFalse(result['within_kv_budget'])
        self.assertEqual(result['max_sequences_by_kv_only'], 1)

    def test_invalid_dimensions(self):
        for tokens in (0, -1, 1.5):
            with self.assertRaises(ValueError):
                estimate(layers=1, kv_heads=1, head_dim=64, tokens=tokens, sequences=1)
