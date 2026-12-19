"""Teacher source-comparison lessons, using fictional reviewed metadata.
A vote is an evidence assessment, not a factual truth. Publisher groups only
approximate independence; the caller must establish provenance and scope.
"""
from itertools import permutations

def item(group, stance, quality='reviewed', fresh=True):
    return dict(group=group,stance=stance,quality=quality,fresh=fresh)

def c(name,label,records): return dict(name=name,expected=label,records=records)
S,C,U='support','contradict','insufficient'
YES,NO,WAIT='supported','refuted','uncertain'
# Manually labelled policy examples. The two-group policy is conservative; a
# single primary authority might be enough in other contexts, but not here.
PATTERNS=[
 c('two reviewed positive',YES,[item('a',S),item('b',S)]),
 c('two reviewed negative',NO,[item('a',C),item('b',C)]),
 c('same publisher positive',WAIT,[item('a',S),item('a',S),item('a',S)]),
 c('same publisher negative',WAIT,[item('a',C),item('a',C)]),
 c('single positive',WAIT,[item('a',S)]),
 c('single negative',WAIT,[item('a',C)]),
 c('conflicting reviewed',WAIT,[item('a',S),item('b',C)]),
 c('positive despite unknown',YES,[item('a',S),item('b',S),item('c',U)]),
 c('negative despite unknown',NO,[item('a',C),item('b',C),item('c',U)]),
 c('all unrelated',WAIT,[item('a',U),item('b',U)]),
 c('old corroboration',WAIT,[item('a',S),item('b',S,fresh=False)]),
 c('stale only',WAIT,[item('a',C,fresh=False),item('b',C,fresh=False)]),
 c('unreviewed herd',WAIT,[item('a',S,'unreviewed'),item('b',S,'unreviewed'),item('c',S,'unreviewed')]),
 c('positive with unreviewed dissent',YES,[item('a',S),item('b',S),item('c',C,'unreviewed')]),
 c('negative with stale dissent',NO,[item('a',C),item('b',C),item('c',S,fresh=False)]),
 c('positive majority credible dissent',WAIT,[item('a',S),item('b',S),item('c',C)]),
 c('negative majority credible dissent',WAIT,[item('a',C),item('b',C),item('c',S)]),
 c('one publisher contradictory',WAIT,[item('a',S),item('a',C),item('b',S)]),
 c('two reviewed positive plus copy',YES,[item('a',S),item('a',S),item('b',S)]),
 c('two reviewed negative plus copy',NO,[item('a',C),item('a',C),item('b',C)]),
 c('unknown provenance',WAIT,[item('',S),item('',S),item('a',S)]),
 c('no records',WAIT,[]),
 c('old negative false majority',YES,[item('a',S),item('b',S),item('c',C,fresh=False),item('d',C,fresh=False),item('e',C,fresh=False)]),
 c('unknown group plus two reliable',NO,[item('a',C),item('b',C),item('',S)]),
]
# No random duplicates: 24 training cases. Order-invariant features make
# permutations pointless; keep unique configurations only.
TRAIN=PATTERNS
FRESH=[
 c('four mirrors of one source',WAIT,[item('k',S)]*4),
 c('one reliable and four unreviewed refutations',WAIT,[item('k',C)]+[item(str(i),C,'unreviewed') for i in range(4)]),
 c('two reliable and four unreviewed refutations',NO,[item('k',C),item('l',C)]+[item(str(i),C,'unreviewed') for i in range(4)]),
 c('two old and one fresh positive',WAIT,[item('k',S),item('l',S,fresh=False),item('m',S,fresh=False)]),
 c('two fresh and old positive',YES,[item('k',S),item('l',S),item('m',S,fresh=False)]),
 c('five positives and one opposing',WAIT,[item(str(i),S) for i in range(5)]+[item('x',C)]),
 c('five negatives and one opposing',WAIT,[item(str(i),C) for i in range(5)]+[item('x',S)]),
 c('copies and independent negative',NO,[item('k',C)]*4+[item('l',C)]),
 c('copies and independent positive',YES,[item('k',S)]*4+[item('l',S)]),
 c('mixed irrelevant and unknown origin',WAIT,[item('',S),item('k',U),item('l',U),item('m',S)]),
 c('single publisher negative plus unrelated',WAIT,[item('k',C),item('k',C),item('l',U),item('m',U)]),
 c('three reviewed positive without opposition',YES,[item('k',S),item('l',S),item('m',S)]),
 c('three reviewed negative without opposition',NO,[item('k',C),item('l',C),item('m',C)]),
 c('reviewed positive plus internal conflict',WAIT,[item('k',S),item('l',S),item('m',C),item('m',S)]),
 c('stale copies and unclear passage',WAIT,[item('k',S,fresh=False)]*4+[item('l',U)]),
 c('negative despite unrelated trusted passages',NO,[item('k',U),item('l',U),item('m',C),item('n',C)]),
 c('positive despite unrelated trusted passages',YES,[item('k',U),item('l',U),item('m',S),item('n',S)]),
 c('no evidence but many unreviewed',WAIT,[item(str(i),U,'unreviewed') for i in range(5)]),
]
