import json
import tempfile
import unittest
from pathlib import Path
import build

class BuildTests(unittest.TestCase):
    def test_importing_first_lecture_keeps_archive_checks_valid(self):
        import shutil
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/'source'
            shutil.copytree(build.ROOT,root,ignore=shutil.ignore_patterns('.git','dist','__pycache__'))
            catalog=json.loads((root/'catalog.json').read_text('utf-8'))
            first=next(e for e in catalog if e['id']==1)
            (root/'catalog.json').write_text(json.dumps([e for e in catalog if e['id']!=1]),'utf-8')
            (root/'lectures/001.md').write_text('---\n'+json.dumps(first)+'\n---\n本文を追加。','utf-8')
            with patch.object(build,'ROOT',root):
                self.test_archive_and_navigation()

    def test_rejects_invalid_reading_time(self):
        for minutes in ['<img src=x onerror=alert(1)>', True, -1, 0]:
            with self.subTest(minutes=minutes), tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp);(root/'lectures').mkdir()
                (root/'catalog.json').write_text('[]','utf-8')
                meta=dict(id=1,title='test',field='test',category='test',keywords=[],minutes=minutes)
                (root/'lectures/001.md').write_text('---\n'+json.dumps(meta)+'\n---\nbody','utf-8')
                with self.assertRaisesRegex(ValueError,'minutes'):
                    build.load_entries(root)

    def test_archive_and_navigation(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            entries = build.build_site(build.ROOT, out)
            self.assertGreaterEqual(len(entries), 32)
            self.assertGreaterEqual(sum(e['available'] for e in entries), 2)
            self.assertIn('世界政府', (out/'lectures/032.html').read_text('utf-8'))
            text = (out/'lectures/031.html').read_text('utf-8')
            self.assertIn('030.html', text)
            self.assertIn('032.html', text)
            self.assertIn('今日の問い', text)
            for entry in entries:
                if not entry['available']:
                    self.assertIn('本文は未収録', (out/entry['url']).read_text('utf-8'))
            self.assertEqual(len(json.loads((out/'search.json').read_text('utf-8'))), len(entries))
            for p in out.rglob('*'):
                self.assertNotIn(p.name, ['lecture-sources.json', 'implementation-plan.md'])

    def test_one_markdown_addition_updates_latest(self):
        import shutil
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)/'source'
            root.mkdir()
            shutil.copytree(build.ROOT/'lectures', root/'lectures')
            shutil.copytree(build.ROOT/'assets', root/'assets')
            shutil.copy(build.ROOT/'catalog.json', root/'catalog.json')
            before=build.load_entries(root)
            new_id=max(e['id'] for e in before)+1
            metadata = dict(id=new_id, title='追加講義', field='数学', category='科学・技術', keywords=['テスト'], date='2026-12-09')
            (root/'lectures'/f'{new_id:03d}.md').write_text('---\n'+json.dumps(metadata,ensure_ascii=False)+'\n---\n# 追加講義\n\n新しい本文。', encoding='utf-8')
            out = Path(tmp)/'site'
            self.assertEqual(len(build.build_site(root,out)),len(before)+1)
            self.assertIn(f'{new_id:03d}.html', (out/'index.html').read_text('utf-8'))
            self.assertIn(f'{new_id:03d}.html', (out/f'lectures/{new_id-1:03d}.html').read_text('utf-8'))

    def test_duplicate_ids_fail(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/'lectures').mkdir()
            (root/'catalog.json').write_text(json.dumps([dict(id=1,title='a',field='a',category='a',keywords=[])]*2),encoding='utf-8')
            with self.assertRaisesRegex(ValueError,'Duplicate'):
                build.load_entries(root)

    def test_raw_html_and_unsafe_links_are_not_executable(self):
        html=build.render_markdown('<script>alert(1)</script>\n\n[x](javascript:alert(1))')
        self.assertNotIn('<script>',html)
        self.assertNotIn('href="javascript:',html)

if __name__ == '__main__':
    unittest.main()
