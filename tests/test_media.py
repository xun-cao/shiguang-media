import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault('SHIGUANG_DATA', tempfile.mkdtemp())
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import media


class ClassifyTests(unittest.TestCase):
    def test_short_audio_is_sound_effect(self):
        kind, sub = media.classify(Path('转场呼啸.mp3'), dur=2, alpha=False)
        self.assertEqual((kind, sub), ('音效', '转场'))

    def test_long_audio_is_music(self):
        kind, _ = media.classify(Path('钢琴曲.mp3'), dur=180, alpha=False)
        self.assertEqual(kind, '音乐')

    def test_alpha_image_is_sticker(self):
        kind, sub = media.classify(Path('红色箭头.png'), dur=0, alpha=True)
        self.assertEqual((kind, sub), ('贴纸', '指示标注'))

    def test_every_kind_has_other(self):
        for subs in media.RULES.values():
            self.assertIn('其他', subs)


class SearchTests(unittest.TestCase):
    def row(self):
        return dict(path='/素材/手绘圈.png', kind='贴纸', sub='指示标注',
                    tags='', alpha=True, gen=False)

    def test_synonym_search(self):
        self.assertGreater(media.search('强调', self.row()), 0)

    def test_no_match(self):
        self.assertEqual(media.search('不存在的东西xyz', self.row()), 0)


class RulesTests(unittest.TestCase):
    def test_user_rules_override_bundled(self):
        with tempfile.TemporaryDirectory() as tmp:
            custom = {'rules': {'音效': {'自定义': '叮咚'}}, 'synonyms': {}}
            (Path(tmp) / 'rules.json').write_text(
                json.dumps(custom, ensure_ascii=False), encoding='utf-8')
            old = media.DATA
            media.DATA = Path(tmp)
            try:
                rules, _ = media.load_rules()
            finally:
                media.DATA = old
            self.assertIn('自定义', rules['音效'])
            self.assertIn('其他', rules['音效'])

    def test_broken_user_rules_fall_back(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / 'rules.json').write_text('{broken', encoding='utf-8')
            old = media.DATA
            media.DATA = Path(tmp)
            try:
                rules, _ = media.load_rules()
            finally:
                media.DATA = old
            self.assertIn('音效', rules)


if __name__ == '__main__':
    unittest.main()
