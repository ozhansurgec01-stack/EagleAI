"""Lesson 60: fail-closed consistency check before returning synthesized claims.

This checks the actual collected evidence and response contract, not truth in
the world. No new searches, model calls, persistence or confidence upgrades.
"""
import re
import json
from dataclasses import replace
from urllib.parse import urlsplit
from . import open_research as r
from .evidence_matching import select_evidence

AGREEMENT='two_publisher_typed_agreement'
PARTIAL='source_reported_unverified'
WIKI=re.compile(r'https://tr\.wikipedia\.org/\?curid=[1-9][0-9]*')


def _block(result, reasons):
    line='Yanıtı göndermeden önce yaptığım kanıt denetiminde bir tutarsızlık buldum. Desteklenmeyen açıklamayı paylaşmadım.'
    result.update(ok=False, answer=line,error=line,teacher_failure_reason='open_self_review',
                  verification_status='unverified',research_status='teacher_open_research',research_sources=[])
    for k in ('research_claims','research_causal_claims','research_inferences'):
        result.pop(k,None)
    report=result['teacher_open_research']
    report['status']='self_review_failed'
    for k in ('value','synthesis_claim_count','causal_claim_count'):
        report.pop(k,None)
    result['teacher_self_review']={'version':'lesson60','status':'blocked','issues':sorted(set(reasons))}
    return result


def review(result,records,request,as_of,*,topic=None,causal=False):
    """Re-extract claims from fetched records; verify citation and status.
    
    Records are internal only and never copied into audit metadata. A failure
    removes the candidate prose and all claims, preserving media independence.
    """
    key='research_causal_claims' if causal else 'research_claims'
    if key not in result:return result
    try:
        return _review(result,records,request,as_of,topic,causal,key)
    except (ValueError,TypeError,KeyError,AttributeError,IndexError):
        return _block(result,['malformed_candidate'])


def _review(result,records,request,as_of,topic,causal,key):
    from . import multi_fact, causal_research, narrative, derived_research
    issues=[]
    claims=result[key]; sources=result['research_sources']; report=result['teacher_open_research']
    max_claims=(max(5, len(request.components) + 2) if getattr(request,'components',()) else 4) if causal else multi_fact.MAX_CLAIMS
    if result['ok'] is not True or not isinstance(claims,list) or not 1<=len(claims)<=max_claims or not isinstance(sources,list):
        return _block(result,['candidate_shape'])
    focus=request.focus if not causal else ''
    if report.get('status') not in ('partial','corroborated'):
        issues.append('candidate_shape')
    if not causal:
        if focus:
            if len(claims)!=1 or claims[0].get('property')!=focus or report.get('property')!=focus or report.get('value')!=claims[0].get('value'):
                issues.append('focus_scope')
        elif len(claims)<2:issues.append('candidate_shape')
    if len(sources)>7:
        return _block(result,['source_limit'])
    # Source IDs must form one unambiguous catalogue. Validate the exact
    # approved host/group, retrieval date, URL and source type independently.
    lookup={}; urls=set()
    fetched={x['url'] for x in report['attempts'] if x.get('status')!='unavailable'}
    for i,src in enumerate(sources,1):
        url=src['url']; group=r.document_group(url); wiki=bool(WIKI.fullmatch(url))
        if type(src['id']) is not int or src['id']!=i or url in urls or src['retrieved_at']!=as_of or src['domain']!=urlsplit(url).hostname or src.get('independently_verified') is not False:
            issues.append('source_metadata')
        if wiki:
            if causal or src['title']!='Türkçe Vikipedi' or src['source_type']!='exact_title_encyclopedia' or report.get('direct_encyclopedia_attempted') is not True:
                issues.append('source_policy')
        elif not group or group!=src['title'] or src['source_type']!='live_publisher_policy' or url not in fetched:
            issues.append('source_policy')
        lookup[src['id']]=src;urls.add(url)
    # Re-extract even denied records. Do not accept a cached value or a
    # fingerprint supplied by the candidate as a new vote.
    validated={}
    for slot,rows in records.items():
        good=[]
        for row in rows:
            url=row['url']; wiki=bool(WIKI.fullmatch(url)); group='Türkçe Vikipedi' if wiki else r.document_group(url)
            passage=row['passage']
            if not group or group!=row['group'] or row['date']!=as_of or r._identity(passage)!=row['fingerprint'] or (not wiki and url not in fetched) or (wiki and report.get('direct_encyclopedia_attempted') is not True):
                issues.append('invalid_evidence_record');continue
            if causal:
                allowed=(slot[0],slot[1],row['positive']) in causal_research.extract(request,passage) and slot[1]==row['value']
            else:
                req=replace(request,subject=r._clean(topic),label=topic) if wiki else request
                allowed=(slot,row['value'],row['display'],row['positive']) in multi_fact.facts(req,passage,as_of)
                allowed=allowed and r.relevant(req,passage) and row.get('reference_only') is wiki
            if not allowed:
                issues.append('invalid_evidence_record');continue
            good.append(row)
        validated[slot]=good
    used=set();seen=set();statuses=[]; expected_lines=[]
    for c in claims:
        value=c['value']
        if type(value) not in (int,str):issues.append('claim_value_type');continue
        slot=(c['relation'],value) if causal else c['property']
        if slot in seen:issues.append('duplicate_claim')
        seen.add(slot)
        rows=validated.get(slot,[])
        positives=[x for x in rows if x['positive']]
        values={x['value'] for x in positives}
        denied={x['value'] for x in rows if not x['positive']}
        if causal:
            if causal_research.reconcile_causal(request,rows)[0]=='conflict':
                issues.append('contradicted_claim')
        elif len(values)>1 or values & denied:
            issues.append('contradicted_claim')
        polarity=c.get('positive',True) if causal else True
        if type(polarity) is not bool:
            issues.append('claim_polarity')
            continue
        if not polarity and (not causal or request.kind!='possibility'):
            issues.append('claim_polarity')
            continue
        eligible=[x for x in rows if x['positive'] is polarity]
        refs=c['source_ids']; status=c['verification'];statuses.append(status)
        if not isinstance(refs,list) or not refs or any(type(i) is not int or i not in lookup for i in refs) or len(set(refs))!=len(refs):
            issues.append('citation_ids');continue
        used.update(refs)
        selected=[]
        for i in refs:
            selected.extend(x for x in eligible if x['url']==lookup[i]['url'] and x['value']==value)
            if not any(x['url']==lookup[i]['url'] and x['value']==value for x in eligible):issues.append('unsupported_citation')
        if not selected:
            issues.append('unsupported_claim');continue
        live=[x for x in selected if not WIKI.fullmatch(x['url'])]
        picks=select_evidence([(i,x['group'],x['fingerprint'],x['date'],x['url'],x['passage']) for i,x in enumerate(live)])
        groups={live[i]['group'] for i in picks}
        if status==AGREEMENT:
            if len(groups)<2 or len(live)!=len(selected):issues.append('unearned_agreement')
            if causal and request.kind=='possibility':
                state,_,matched=causal_research.reconcile_causal(request,selected)
                if state!='corroborated':
                    issues.append('temporal_agreement_mismatch')
                elif {x['url'] for x in matched}!={lookup[i]['url'] for i in refs}:
                    issues.append('temporal_citation_mismatch')
        elif status==PARTIAL:
            if len(refs)!=1 or len(groups)>1:issues.append('partial_scope')
        else:issues.append('unknown_verification')
        # Build the line again from evidence; no free prose additions or
        # altered display values may pass as supported facts.
        if causal:
            render_status='corroborated' if status==AGREEMENT else 'partial'
            options={causal_research.render_line(request,slot[0],value,render_status,x,refs)
                     for x in selected if x['url']==lookup[refs[0]]['url']}
        else:
            display=c['display']
            if not any(x['display']==display for x in selected if x['url']==lookup[refs[0]]['url']):issues.append('display_mismatch')
            options=set()
        expected_lines.append(options)
    if used!=set(lookup):issues.append('unused_source')
    if causal:
        for slot in seen:
            if slot[0]=='explicit_effect' and ('operation',slot[1].split(' -> ')[0]) not in seen:issues.append('missing_causal_premise')
    else:
        if any(c['property'] in report.get('synthesis_conflicts',[]) for c in claims):issues.append('contradicted_claim')
        if 'definition' in report.get('synthesis_conflicts',[]):issues.append('contradicted_definition')
    verified=bool(statuses) and all(s==AGREEMENT for s in statuses)
    if result['verification_status']!=(AGREEMENT if verified else 'mixed_claim_evidence') or result['research_status']!=('teacher_open_typed_corroboration' if verified else 'partial') or report['status']!=('corroborated' if verified else 'partial'):
        issues.append('global_confidence_mismatch')
    # Inspect actual answer prefix, each exact cited clause and the fixed
    # disclosure. Anything extra is rejected rather than silently repaired.
    body,sep,note=result['answer'].partition('\n\n')
    if causal:
        if 'research_inferences' in result:issues.append('unexpected_inferences')
        label=request.label or request.subject
        if request.kind=='why':label+=' — '+(request.related_label or request.related)
        prefix=label+' — kaynaklara dayalı açıklama:\n'
        if not body.startswith(prefix):issues.append('answer_mismatch')
        body=body[len(prefix):]
        parts=body.split('\n')
        expected_note=('Dört bileşenin görevleri ve çevrim sırası iki ayrı yayıncının metinlerinde destekleniyor.'
                       if getattr(request, 'components', ()) and verified else
                       'Bu ifadeler ayrı ayrı iki yayıncıda uyuşuyor; tek veya kesin neden oldukları kanıtlanmış değildir.' if verified else
                       'Tek yayıncıya dayanan ifadeler bağımsız doğrulanmadı; bunlar kesin veya tek neden olarak sunulmuyor.')
        if request.kind in ('possibility','conditional'):
            from .hypothetical_research import note as hypothetical_note
            expected_note=hypothetical_note(verified)
        conflicts=sum(causal_research.reconcile_causal(request,rows)[0]=='conflict' for rows in validated.values())
        if report.get('causal_conflict_count')!=conflicts:issues.append('conflict_count_mismatch')
        if conflicts:expected_note+=' Çelişen ilişkileri ve onlara bağlı sonuçları dışarıda bıraktım.'
    else:
        conflicts=[f for f in multi_fact.ORDER if len({x['value'] for x in validated.get(f,[]) if x['positive']})>1 or ({x['value'] for x in validated.get(f,[]) if x['positive']} & {x['value'] for x in validated.get(f,[]) if not x['positive']})]
        if report.get('synthesis_conflicts')!=conflicts:issues.append('conflict_count_mismatch')
        if 'definition' in conflicts:issues.append('contradicted_definition')
        # Recompose only after independently validating every value, source
        # ID and evidence class. A shared citation cannot lend support to
        # another claim with differing evidence.
        if not issues:
            expected=derived_research.derive(claims,conflicts)
            if json.dumps(result.get('research_inferences',[]),sort_keys=True)!=json.dumps(expected,sort_keys=True):
                issues.append('derived_inference_mismatch')
            if result['answer']!=narrative.compose(topic,claims,sources,conflicts,multi_fact.LABELS,focus=focus):
                issues.append('answer_mismatch')
    if causal and (not sep or note!=expected_note or len(parts)!=len(expected_lines) or any(part not in options for part,options in zip(parts,expected_lines))):
        issues.append('answer_mismatch')
    count_key='causal_claim_count' if causal else 'synthesis_claim_count'
    if report.get(count_key)!=len(claims):issues.append('claim_count_mismatch')
    if issues:return _block(result,issues)
    result['teacher_self_review']={'version':'lesson60','status':'passed','checked_claims':len(claims),
                                   'checked_sources':len(sources),'checked_inferences':len(result.get('research_inferences',[])),'scope':'evidence_and_response_consistency'}
    return result
