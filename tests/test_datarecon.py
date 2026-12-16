import tempfile
import unittest
from pathlib import Path
from ectolink_datarecon import reconcile

class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.a, self.b = (Path(self.tmp.name)/x for x in ('a.csv','b.csv'))

    def run_case(self,a,b,**kw):
        self.a.write_text(a,encoding='utf-8')
        self.b.write_text(b,encoding='utf-8')
        return reconcile(self.a,self.b,keys=['region'],metric='amount',scale=2,**kw)

    def test_reordered_rows(self):
        r=self.run_case('region,amount\nA,0.10\nA,0.20\nB,-1.01\n','region,amount\nB,-1.01\nA,0.20\nA,0.10\n')
        self.assertEqual(r['status'],'PASS')
        self.assertEqual(r['source_rows'],3)
        self.assertEqual(r['differences'],[])

    def test_offsetting_group_differences(self):
        r=self.run_case('region,amount\nA,10\nB,20\n','region,amount\nA,20\nB,10\n')
        self.assertEqual(r['status'],'FAIL')
        self.assertEqual([x['key'] for x in r['differences']],[['A'],['B']])

    def test_missing_group_and_duplicate_rows(self):
        r=self.run_case('region,amount\nA,0\nB,0\n','region,amount\nA,0\nA,0\n')
        self.assertEqual(r['status'],'FAIL')
        self.assertEqual(len(r['differences']),2)

    def test_missing_metric(self):
        with self.assertRaises(ValueError): self.run_case('region,amount\nA,\n','region,amount\nA,0\n')

    def test_extra_field(self):
        with self.assertRaises(ValueError): self.run_case('region,amount\nA,1,2\n','region,amount\nA,1\n')

    def test_duplicate_header(self):
        with self.assertRaises(ValueError): self.run_case('region,amount,amount\nA,1,2\n','region,amount\nA,1\n')

    def test_precision_not_silently_rounded(self):
        with self.assertRaises(ValueError): self.run_case('region,amount\nA,0.001\n','region,amount\nA,0\n')

    def test_group_limit(self):
        with self.assertRaises(ValueError): self.run_case('region,amount\nA,1\nB,2\n','region,amount\nA,1\n',max_groups=1)

    def test_no_implicit_key_normalization(self):
        r=self.run_case('region,amount\n001,1\n','region,amount\n1,1\n')
        self.assertEqual(r['status'],'FAIL')

    def test_composite_keys_preserve_literal_identifiers(self):
        self.a.write_text('region,period,count\nNorth,1,8\nNorth,001,12\nSouth,1,4\n', encoding='utf-8')
        self.b.write_text('region,period,count\nNorth,1,10\nNorth,001,10\nSouth,1,4\n', encoding='utf-8')
        broad = reconcile(self.a, self.b, keys=['region'], metric='count')
        self.assertEqual((broad['status'], broad['difference_count']), ('PASS', 0))
        detailed = reconcile(self.a, self.b, keys=['region', 'period'], metric='count')
        self.assertEqual((detailed['status'], detailed['difference_count']), ('FAIL', 2))
        self.assertEqual(
            [(d['key'], d['source']['sum_scaled_integer'], d['target']['sum_scaled_integer'])
             for d in detailed['differences']],
            [(['North', '001'], '12', '10'), (['North', '1'], '8', '10')],
        )

    def test_header_only_and_empty_key(self):
        with self.assertRaises(ValueError): self.run_case('region,amount\n','region,amount\n')
        with self.assertRaises(ValueError): self.run_case('region,amount\n,1\n','region,amount\nA,1\n')

    def test_record_limit(self):
        with self.assertRaises(ValueError):
            self.run_case('region,amount,notes\nA,1,"'+('x'*70000)+'"\n','region,amount\nA,1\n')

    def test_multiline_record_limit(self):
        with self.assertRaises(ValueError):
            self.run_case('region,amount,notes\nA,1,"'+('x'*40000)+'\n'+('x'*40000)+'"\n','region,amount\nA,1\n')

    def test_too_many_columns(self):
        header='region,amount,'+','.join('col'+str(i) for i in range(255))+'\n'
        with self.assertRaises(ValueError):
            self.run_case(header+'A,1,'+','.join(['x']*255)+'\n','region,amount\nA,1\n')

    def test_key_limit(self):
        with self.assertRaises(ValueError):
            self.run_case('region,amount\n'+('x'*257)+',1\n','region,amount\nA,1\n')

    def test_report_limit(self):
        a='region,amount\n'+''.join(f'R{i:04},1\n' for i in range(1001))
        b=a.replace(',1\n',',2\n')
        r=self.run_case(a,b)
        self.assertEqual(r['status'],'FAIL')
        self.assertEqual(r['difference_count'],1001)
        self.assertEqual(len(r['differences']),1000)
        self.assertTrue(r['differences_truncated'])

    def test_equal_aggregate_not_row_equality(self):
        r=self.run_case('region,amount\nA,1\nA,3\n','region,amount\nA,2\nA,2\n')
        self.assertEqual(r['status'],'PASS')
        self.assertEqual(r['scope'],'group_counts_and_fixed_scale_sums_only')

    def test_multiline_quoted_fields(self):
        a='region,amount,notes\nA,1,"first\nsecond"\n'
        self.assertEqual(self.run_case(a,a)['status'],'PASS')

    def test_invalid_utf8(self):
        self.a.write_bytes(b'region,amount\nA,1\n\xff')
        self.b.write_text('region,amount\nA,1\n')
        with self.assertRaises(ValueError):
            reconcile(self.a,self.b,keys=['region'],metric='amount')

    def test_unclosed_quote(self):
        import csv
        with self.assertRaises(csv.Error):
            self.run_case('region,amount\n"A,1\n','region,amount\nA,1\n')

    def test_input_immutability(self):
        for data in (b'region,amount\nA,1\n', b'region,amount\r\nA,1\r\n'):
            with self.subTest(line_endings=data):
                self.a.write_bytes(data)
                self.b.write_bytes(data)
                result = reconcile(self.a,self.b,keys=['region'],metric='amount',scale=2)
                self.assertEqual(result['status'],'PASS')
                self.assertEqual(self.a.read_bytes(),data)
                self.assertEqual(self.b.read_bytes(),data)

    def test_input_is_regular(self):
        self.b.write_text('region,amount\nA,1\n')
        with self.assertRaises(ValueError):
            reconcile(self.a.parent,self.b,keys=['region'],metric='amount')

    def test_key_count_bound(self):
        keys=[f'k{i}' for i in range(9)]
        with self.assertRaises(ValueError):
            reconcile(self.a,self.b,keys=keys,metric='amount')

if __name__=='__main__': unittest.main()
