"""Operator-only local CLI for explicit reviewed public-evidence learning."""
import argparse,json
from pathlib import Path
from .integration import current_day,ROOT
from .knowledge import PublicKnowledge
def main():
    parser=argparse.ArgumentParser(description='Review and add public count evidence; no private data.')
    parser.add_argument('--db',required=True)
    parser.add_argument('--file',default=str(ROOT/'reviewed_seed.json'))
    parser.add_argument('--approve-reviewed',action='store_true',help='Operator accepts the exact source records in this file; no automatic review.')
    args=parser.parse_args()
    if not args.approve_reviewed:parser.error('explicit --approve-reviewed required')
    dataset=json.loads(Path(args.file).read_text(encoding='utf-8'))
    db=PublicKnowledge(args.db);results=[]
    try:
        for row in dataset['cases']:
            results.append(db.learn(row['question'],row['sources'],as_of=current_day(),approved=True,origin='trusted_reviewer'))
    finally:db.close()
    print(json.dumps(results,ensure_ascii=False,indent=2))
    return 0 if all(r['status'] in ('learned','already_known') for r in results) else 1
if __name__=='__main__':raise SystemExit(main())
