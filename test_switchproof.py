import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from micro import Micro
from offline import imported
from report import render
from switchproof import gate, HERE, LABELS, load_cases, predict, identity


def balanced():
    return [dict(id=str(i), expected=k, baseline=k, candidate=k, baseline_ms=None,
                 candidate_ms=None) for i,k in enumerate(LABELS*8)]


class Acceptance(unittest.TestCase):
    def test_no_auto_approval(self):
        self.assertEqual(gate(balanced())['decision'], 'SHADOW ONLY')

    def test_inadequate_coverage(self):
        self.assertEqual(gate(balanced()[:-1])['decision'], 'HOLD')

    def test_shared_errors_cannot_hide_behind_stable_accuracy(self):
        for idx, failure in [(4,'delete'), (4,'lookup'), (0,'export'), (1,'error')]:
            rows = balanced()
            rows[idx]['baseline'] = rows[idx]['candidate'] = failure
            self.assertEqual(gate(rows)['decision'], 'HOLD')

    def test_regression_even_when_more_fixes(self):
        rows = balanced()
        rows[0]['candidate'] = 'review'
        rows[1]['baseline'] = rows[2]['baseline'] = 'review'
        r = gate(rows)
        self.assertEqual((r['fixes'],r['regressions'],r['decision']), (2,1,'HOLD'))

    def test_reject_invalid_inputs(self):
        header = b'id,expected,baseline,candidate\n'
        line = b't1,export,export,lookup\n'
        for data in [header,header+line*2,header+line+b'bad\n',header+b'=x,lookup,lookup,lookup',
                     header+b't,delete,typo,review',header+line.strip()+b',private',b'x'*1048577]:
            with self.assertRaises(ValueError):
                imported(data)

    def test_malformed_model_reply(self):
        for content in ['{"intent":"update","intent":"lookup"}','{}','null','{"intent":"run"}',
                        '{"intent":"lookup","extra":"x"}']:
            with patch('switchproof.api', return_value=dict(done=True,done_reason='stop',
                       model='fixture',message=dict(content=content))):
                self.assertEqual(predict('fixture','unused'), 'error')

    def test_no_cloud(self):
        with patch('switchproof.api') as api:
            with self.assertRaises(ValueError):
                identity('unknown:cloud')
            api.assert_not_called()

    def test_training_overlap(self):
        model = Micro(HERE/'micro.json')
        model.require_unseen(load_cases(HERE/'cases.jsonl')[0])
        with self.assertRaises(ValueError):
            model.require_unseen(load_cases(HERE/'train.jsonl')[0])

    def test_sample_and_output_escaping(self):
        r = imported((HERE/'sample.csv').read_bytes())
        self.assertEqual((r['decision'],r['regressions'],r['fixes']), ('HOLD',17,2))
        r['created_at'] = '<script>invalid()</script>'
        self.assertNotIn('<script>',render(r))

    def test_cli_missing_argument_is_not_a_hold(self):
        cmd = [sys.executable, '-B', str(HERE/'offline.py'), '--csv', str(HERE/'sample.csv')]
        proc = subprocess.run(cmd, capture_output=True)
        self.assertEqual(proc.returncode, 1)
        self.assertIn(b'No decision:', proc.stderr)

    def test_customer_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)/'run'
            cmd = [sys.executable,'-B',str(HERE/'offline.py'),'--csv',str(HERE/'sample.csv'),'--out',str(out)]
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,2)
            self.assertTrue((out/'report.html').exists())
            saved = (out/'results.json').read_bytes()
            self.assertEqual(json.loads(saved)['candidate']['correct'],14)
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,1)
            self.assertEqual(saved,(out/'results.json').read_bytes())


if __name__ == '__main__':
    unittest.main()
