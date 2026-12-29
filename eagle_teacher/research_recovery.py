"""Lesson 68: bounded, evidence-driven gap detection and recovery planning.

This module never creates facts, changes verification, or performs network
operations. Retry queries are generated from already validated request slots.
"""
def gap(report, state, supported=()):
    if state=='conflict':return 'conflicting_evidence'
    if state=='corroborated':return 'none'
    if supported or state=='partial':return 'independent_confirmation_missing'
    attempts=report.get('attempts',[])
    if not attempts:return 'page_budget_exhausted' if any(x.get('policy_candidates') for x in report.get('discovery',[])) else 'no_policy_candidates'
    if all(x.get('status')=='unavailable' for x in attempts):return 'pages_unavailable'
    return 'direct_evidence_missing'


def retry_phrase(request, previous_query, reason, *, last=False):
    """Use a different wording without dropping the requested property."""
    subject=getattr(request, 'discovery_topic', '') or request.alternate_label or request.label or request.subject
    if reason=='independent_confirmation_missing':return previous_query
    if request.focus:
        from .research_focus import TERMS
        alternatives={'moons':'natural satellites count','orbit':'orbital body','location':'where located',
            'height_m':'how tall','width_m':'how wide','length_m':'how long','diameter_m':'diameter',
            'depth_m':'how deep','area_m2':'surface area','floors':'storeys stories','built':'construction date',
            'founded':'establishment date','opened':'opening date','discovered':'discovery date',
            'discoverer':'discoverer','designer':'designer architect','author':'author','inventor':'inventor',
            'founder':'founder','material':'construction material'}
        return subject+' '+alternatives.get(request.focus,TERMS[request.focus][1])
    if request.kind=='mechanism':
        if getattr(request, 'components', ()):
            return subject + ' component functions compressor condenser expansion valve evaporator engineering textbook'
        if reason in (
            'no_policy_candidates',
            'pages_unavailable',
            'direct_evidence_missing',
        ):
            return subject+(
                ' operating principles components university'
                if last else ' working process scientific explanation'
            )
        return subject+(' operating principle' if last else ' working process')
    if request.kind=='why':
        return subject+' '+(request.related_label or request.related)+' causes explanation'
    if request.kind=='possibility':
        terms={'disappear':'disappearance loss','change':'change evolution','freeze':'freezing',
               'melt':'melting','grow':'growth','shrink':'shrinking'}
        alternatives = {
            'disappear': 'long term loss lifetime scientific estimates',
            'change': 'long term transformation scientific observations',
            'freeze': 'solidification conditions scientific observations',
            'melt': 'melting process scientific observations',
            'grow': 'growth process scientific observations',
            'shrink': 'long term decline scientific observations',
        }

        return subject+' '+(
            alternatives[request.related]
            if last else terms[request.related]
        )
    if request.kind=='conditional':
        from .hypothetical_research import CONDITIONS
        return 'if '+subject+' '+CONDITIONS[request.related][1]+' effect'
    return previous_query


def annotate(result):
    """A separate report, never a new claim. Broad overviews are open-ended."""
    report=result.get('teacher_open_research')
    if not isinstance(report,dict):return result
    state=report.get('status','insufficient')
    supported={s.get('title') for s in result.get('research_sources',[]) if isinstance(s,dict)}
    reasons=[]
    if state in ('disabled','invalid_date','self_review_failed'):
        reasons.append(state)
    elif report.get('missing_operands'):
        reasons.append('comparison_operand_missing')
        if state=='conflict':reasons.append('conflicting_evidence')
    else:
        reason=gap(report,state,supported)
        if reason!='none':reasons.append(reason)
        if report.get('causal_conflict_count') or report.get('synthesis_conflicts'):
            if 'conflicting_evidence' not in reasons:reasons.append('conflicting_evidence')
    kind=report.get('property')
    # Even a supported definition is not a complete account of a topic.
    if kind in ('definition','overview') and 'open_ended_scope' not in reasons:
        reasons.append('open_ended_scope')
    result['research_gaps']={
        'version':'lesson68','remaining':reasons,
        'retries':len(report.get('recovery_attempts',[])),
        'status':'supported_scope' if not reasons else 'incomplete',
        'scope':kind,
    }
    if report.get('missing_operands'):
        result['research_gaps']['missing_operands']=report['missing_operands']
    return result
