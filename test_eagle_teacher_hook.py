"""Verify the exact hook in eagle_api.py, without importing Flask."""
import ast
import os
import unittest
from pathlib import Path
from unittest.mock import patch
class Hook(unittest.TestCase):
    def block(self):
        tree=ast.parse(Path(__file__).with_name('eagle_api.py').read_text(encoding='utf-8'))
        fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='sohbet')
        candidates=[n for n in fn.body if isinstance(n,ast.If) and 'EAGLE_TEACHER_MODE' in ast.unparse(n.test)]
        self.assertEqual(len(candidates),1)
        node=candidates[0]
        self.assertTrue(ast.unparse(node.test).startswith('not file_base64 and mesaj'))
        # Wrap exact original statement as function, with only test globals.
        src='def hook(mesaj,file_base64,data):\n'+'\n'.join('    '+line for line in ast.unparse(node).splitlines())+'\n    return None'
        ns={'os':os,'jsonify':lambda x:x};exec(src,ns)
        return ns['hook']
    def test_hook_off_or_attachment(self):
        h=self.block()
        for mode,attachment in [('off',None),('serve','image')]:
            with patch.dict(os.environ,{'EAGLE_TEACHER_MODE':mode}),patch('eagle_teacher.integration.maybe_answer') as maybe:
                self.assertIsNone(h('Mars kaç uydusu var?',attachment,{}));maybe.assert_not_called()
    def test_hook_passes_history(self):
        h=self.block();history=[{'role':'user','text':'Mars kaç uydusu var?'},{'role':'assistant','text':'2'}]
        with patch.dict(os.environ,{'EAGLE_TEACHER_MODE':'serve'}),patch('eagle_teacher.integration.maybe_answer',return_value={'ok':True,'answer':'2'}) as maybe:
            self.assertEqual(h('Neden?',None,{'history':history}),{'ok':True,'answer':'2'});maybe.assert_called_once_with('Neden?',history=history)
    def test_hook_exception_falls_through(self):
        h=self.block()
        with patch.dict(os.environ,{'EAGLE_TEACHER_MODE':'serve'}),patch('eagle_teacher.integration.maybe_answer',side_effect=RuntimeError('fault')):
            self.assertIsNone(h('Mars kaç uydusu var?',None,{}))
if __name__=='__main__':unittest.main()
