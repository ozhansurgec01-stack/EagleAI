import unittest
from eagle_bulk_import import bulk_import

class BulkTests(unittest.TestCase):
    def test_batches(self):
        batches, delays = [], []
        def ingest(store,titles):
            batches.append(titles)
            return len(titles)
        count = bulk_import(None,"Science",45,
                            discover_fn=lambda c,n:[str(i) for i in range(80)],
                            ingest_fn=ingest,sleep=delays.append)
        self.assertEqual(count,45)
        self.assertEqual([len(b) for b in batches],[20,20,5])
        self.assertEqual(delays,[5,5])

    def test_limit(self):
        with self.assertRaises(ValueError):
            bulk_import(None,"Science",101)
