"""Order-independent evidence selection, not a claim of editorial independence."""
from collections import defaultdict
import re
import unicodedata

def excerpt_key(passage,number_words):
    # Ignore cosmetic differences. A lengthy nearly identical sentence with
    # only number formatting changed is treated as a possible copy. Short
    # factual formulas remain distinguishable across approved publishers.
    exact=' '.join(re.findall(r'\w+',unicodedata.normalize('NFKC',passage).casefold()))
    words=exact.split()
    numeric=' '.join(str(number_words.get(w,w)) for w in words)
    key=numeric if len(words)>=10 else exact
    return key,exact,numeric

def select_evidence(candidates):
    """Select at most one record per excerpt and maximize distinct publishers.

    Candidates: (record_index, group, key, date, url, passage).
    A bipartite maximum matching guarantees ordering cannot alter whether
    two distinct publishers have distinguishable excerpts.
    """
    graph=defaultdict(set)
    edges=defaultdict(list)
    for i,group,key,day,url,passage in candidates:
        graph[group].add(key)
        edges[group,key].append((day,url,passage,i))
    owner={}
    def assign(group,seen):
        for key in sorted(graph[group]):
            if key in seen:continue
            seen.add(key)
            if key not in owner or assign(owner[key],seen):
                owner[key]=group
                return True
        return False
    for group in sorted(graph):assign(group,set())
    # Retain additional distinct excerpts for reviewed records. Redundant
    # copies cannot claim another publisher vote or inflate source lists.
    for group,key in sorted(edges):
        owner.setdefault(key,group)
    selected=set()
    for key,group in owner.items():
        rows=edges[group,key]
        freshest=max(row[0] for row in rows)
        selected.add(min((url,passage,i) for day,url,passage,i in rows if day==freshest)[2])
    return selected
