import io
import unittest
from strata.engine import Model, evaluate, history, records
from strata.__main__ import render
from tempfile import TemporaryDirectory
from pathlib import Path
import subprocess


class Tests(unittest.TestCase):
    def setUp(self):
        self.m = Model(cap=2)
        for name in ['A', 'A', 'B']:
            self.m.add(name, {'x': 3, 'y': None})
        self.m.add('B', {'x': 2})

    def test_score(self):
        self.assertEqual(self.m.report(5)['links'][0]['score'], .75)

    def test_share(self):
        self.assertEqual(self.m.report(5)['rows'][0]['share'], .5)

    def test_churn(self):
        self.assertEqual(self.m.churn['x'], 11)
        self.assertEqual(self.m.binary['y'], 3)

    def test_cap(self):
        self.m.add('A', dict.fromkeys('xyz', 1))
        self.assertEqual(self.m.support['x'], 4)
        self.assertEqual(self.m.skipped, 1)

    def test_holdout(self):
        result = evaluate(self.m, [('C', {'x': 1, 'z': 2})])
        self.assertEqual(result['hits'], 0)
        self.assertNotIn('z', self.m.support)

    def test_suggest(self):
        self.assertEqual(self.m.suggest(['x']), ['y'])
        self.assertEqual(self.m.suggest(['x','y']), [])

    def test_chunk(self):
        data = b'a'*65537
        self.assertEqual(list(records(io.BytesIO(data+b'\0x\0'))), [data,b'x'])

    def test_html(self):
        self.assertNotIn('</script><img', render({'path':'</script><img'}))

    def test_git(self):
        with TemporaryDirectory() as tmp:
            def git(*args):
                subprocess.run(['git','-C',tmp,'-c','user.name=A','-c',
                                'user.email=a@example.invalid','-c','commit.gpgSign=false',
                                *args], check=True)
            git('init','-q')
            Path(tmp,'a\nb\t').write_bytes(b'a\n')
            Path(tmp,'blob').write_bytes(b'\0data')
            git('add','.')
            git('commit','-qm','first')
            git('commit','--allow-empty','-qm','second')
            self.assertEqual(list(history(tmp,10)), [(b'A',{}),(b'A',{'a\nb\t':1,'blob':None})])
