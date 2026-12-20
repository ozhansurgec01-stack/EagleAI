"""New harder live-source wording test; keep safe abstentions visible."""
import json
from pathlib import Path
from research_live_v2_test import evaluate
from research_planner import train
import research_count_v3 as v3
if __name__=='__main__':
    p=Path(__file__).parent;data=json.loads((p/'research_live_fresh_fixtures.json').read_text());res=evaluate(v3,data,train());print({k:v for k,v in res.items() if k!='cases'});(p/'research_live_fresh_results.json').write_text(json.dumps(res,ensure_ascii=False,indent=2))
