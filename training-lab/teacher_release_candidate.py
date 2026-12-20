"""Opt-in, read-only candidate facade for future EagleAI API integration.
No Flask imports, no production wiring, no automatic memory writes.
Trusted routing, auth, consent, and review must be supplied server-side.
"""
from research_retry import research,retry_plan
from memory_brain import command
class TeacherRelease:
    def __init__(self,knowledge,*,mode='off',provider_factory=None,context=None):
        if mode not in ('off','shadow','serve'):raise ValueError('invalid mode')
        self.knowledge=knowledge;self.mode=mode;self.provider_factory=provider_factory;self.context=context
    def public(self,question,*,route,as_of,permission=False,has_attachment=False):
        def skip(reason):return dict(handled=False,reason=reason,changed=False)
        if self.mode=='off':return skip('disabled')
        # Route must be determined by existing server specialist dispatch, not
        # client-provided arbitrary route names or model output.
        if route!='public_research' or has_attachment:return skip('existing_route_priority')
        p=retry_plan(self.knowledge.pm,question,permission=True)
        if p.get('status')!='planned':return skip('unsupported_public_scope')
        z=self.knowledge.recall(question,as_of=as_of)
        if z['status']!='remembered_verified':
            if permission is not True or self.provider_factory is None:return skip('research_not_authorized_or_unavailable')
            try:provider=self.provider_factory(p)
            except Exception:return skip('provider_unavailable')
            z=research(question,provider,permission=True,planner=self.knowledge.pm,model=self.knowledge.em,as_of=as_of)
        if z['status'] not in ('corroborated','remembered_verified'):return dict(handled=False,reason='insufficient_or_conflict',candidate=z,changed=False)
        # No execution or database write. Shadow mode never answers user.
        return dict(handled=self.mode=='serve',reason='verified_candidate',candidate=z,changed=False)
    def private_shadow(self,owner,session,message,*,authenticated=False,origin='external',route='other'):
        if self.mode=='off' or self.context is None or authenticated is not True or origin!='user' or route!='memory_read':return dict(handled=False,reason='disabled_or_scope',changed=False)
        if not isinstance(message,str) or command(message)[0] in ('remember','forget','correct'):return dict(handled=False,reason='mutation_not_supported',changed=False)
        # Isolated read-only shadow, no claim of existing user account integration.
        z=self.context.process(owner,session,message,origin=origin)
        return dict(handled=False,reason='private_shadow_only',candidate=z,changed=False)
