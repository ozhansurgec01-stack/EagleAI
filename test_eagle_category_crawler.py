import unittest
from eagle_category_crawler import crawl

class CrawlTests(unittest.TestCase):
    def test_cycle_and_pagination(self):
        def fetch(name,cont):
            if cont:
                return {"query":{"categorymembers":[{"ns":0,"title":"B"}]}}
            if name=="Kategori:Root":
                return {"query":{"categorymembers":[{"ns":0,"title":"A"},{"ns":14,"title":"Kategori:Child"}]},"continue":{"cmcontinue":"next"}}
            return {"query":{"categorymembers":[{"ns":14,"title":"Kategori:Root"},{"ns":0,"title":"A"},{"ns":0,"title":"C"}]}}
        self.assertEqual(crawl("Root",10,fetch=fetch,sleep=lambda n:None),["A","B","C"])

    def test_budget(self):
        calls=[]
        def fetch(name,cont):
            calls.append(name)
            return {"query":{"categorymembers":[]},"continue":{"cmcontinue":"next"}}
        self.assertEqual(crawl("Root",10,max_requests=2,fetch=fetch,sleep=lambda n:None),[])
        self.assertEqual(len(calls),2)
