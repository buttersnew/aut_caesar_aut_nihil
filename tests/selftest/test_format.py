"""The module formatter (aux_functions/format_module.py)."""
import sys
import unittest

from mstest import paths

sys.path.insert(0, str(paths.REPO / "aux_functions"))
import format_module as fm  # noqa: E402


def fmt(text):
    return fm.format_text(text.replace("\r\n", "\n"))


class Layout(unittest.TestCase):
    def test_script_entry_and_try_blocks(self):
        source = (
            'scripts = [\n'
            '  ("a",[\n'
            '\t(assign, ":x", 1),\n'
            '  (try_begin),\n'
            '        (eq, ":x", 1),\n'
            '    (else_try),\n'
            '          (assign, ":x", 2),\n'
            '(try_end),\n'
            '  ]),\n'
            ']\n')
        self.assertEqual(fmt(source), (
            'scripts = [\n'
            '("a", [\n'
            '    (assign, ":x", 1),\n'
            '    (try_begin),\n'
            '        (eq, ":x", 1),\n'
            '    (else_try),\n'
            '        (assign, ":x", 2),\n'
            '    (try_end),\n'
            ']),\n'
            ']\n'))

    def test_nested_try_and_try_for(self):
        source = ('x = [\n("a", [\n(try_for_range, ":i", 0, 3),\n(try_begin),\n(eq, ":i", 1),\n(try_end),\n'
                  '(try_end),\n(assign, ":y", 0),\n]),\n]\n')
        self.assertEqual(fmt(source), (
            'x = [\n("a", [\n    (try_for_range, ":i", 0, 3),\n        (try_begin),\n            (eq, ":i", 1),\n'
            '        (try_end),\n    (try_end),\n    (assign, ":y", 0),\n]),\n]\n'))

    def test_dialog_entry_stays_flush(self):
        source = ('d = [\n[anyone, "a", [\n  (eq, 1, 1),\n  ],"Hi.",\n"b", [\n  (assign, ":x", 1),\n  ]],\n]\n')
        self.assertEqual(fmt(source), (
            'd = [\n[anyone, "a", [\n    (eq, 1, 1),\n], "Hi.",\n"b", [\n    (assign, ":x", 1),\n]],\n]\n'))

    def test_entry_continuation_lines_are_indented(self):
        source = 'a = [\n["walk", 0, 0,\n[1.0, "man_walk"],\n],\n]\n'
        self.assertEqual(fmt(source), 'a = [\n["walk", 0, 0,\n    [1.0, "man_walk"],\n],\n]\n')

    def test_menu_entry_nests(self):
        source = 'm = [\n("camp", 0,\n"Text",\n"none", [\n(assign, ":x", 1),\n], [\n("leave", [], "Leave.", [\n(change_screen_return),\n]),\n]),\n]\n'
        self.assertEqual(fmt(source), (
            'm = [\n("camp", 0,\n    "Text",\n    "none", [\n        (assign, ":x", 1),\n    ], [\n'
            '        ("leave", [], "Leave.", [\n            (change_screen_return),\n        ]),\n    ]),\n]\n'))

    def test_blank_line_between_entries(self):
        source = 's = [\n("a", [\n(assign, ":x", 1),\n]),\n# script_b\n("b", []),\n\n("c", []),\n]\n'
        expected = 's = [\n("a", [\n    (assign, ":x", 1),\n]),\n\n# script_b\n("b", []),\n\n("c", []),\n]\n'
        self.assertEqual(fm.format_text(source, separate=True), expected)
        self.assertEqual(fm.format_text(expected, separate=True), expected)
        self.assertNotIn("\n\n#", fmt(source))
        self.assertTrue(fm.separate_entries("module_scripts_dplmc.py"))
        self.assertTrue(fm.separate_entries("module_game_menus.py"))
        self.assertFalse(fm.separate_entries("module_dialogs.py"))

    def test_continuation_inside_a_call(self):
        source = 'x = [\n("a", [\n(call_script, "script_x", 1,\n2),\n]),\n]\n'
        self.assertEqual(fmt(source), 'x = [\n("a", [\n    (call_script, "script_x", 1,\n        2),\n]),\n]\n')


class Spacing(unittest.TestCase):
    def test_commas_brackets_and_comments(self):
        self.assertEqual(fmt('x = [( 1 ,2,3 ),(4,5 )]  #c\n'), 'x = [(1, 2, 3), (4, 5)] #c\n')

    def test_trailing_comma_before_bracket(self):
        self.assertEqual(fmt('x = [(1,2,),]\n'), 'x = [(1, 2,),]\n')

    def test_trailing_whitespace_and_blank_lines(self):
        self.assertEqual(fmt('x = [\n  \n(1,2),   \n]\n'), 'x = [\n\n(1, 2),\n]\n')

    def test_other_operators_are_left_alone(self):
        self.assertEqual(fmt('x = [(7 * 24,[]),(24*3,[])]\n'), 'x = [(7 * 24, []), (24*3, [])]\n')


class Untouched(unittest.TestCase):
    def test_strings_and_comment_text(self):
        source = 'x = [\n("a", "line one\\\n\tline two  ,x"),\n# (foo,bar)\t,\n]\n'
        out = fmt(source)
        self.assertIn('"line one\\\n\tline two  ,x"', out)
        self.assertIn('# (foo,bar)\t,', out)

    def test_commented_out_code_follows_the_code_around_it(self):
        source = 'x = [\n("a", [\n(try_begin),\n# (foo, bar),\n(eq, 1, 1),\n(try_end),\n]),\n]\n'
        self.assertEqual(fmt(source), 'x = [\n("a", [\n    (try_begin),\n        # (foo, bar),\n        (eq, 1, 1),\n    (try_end),\n]),\n]\n')

    def test_python_statements_keep_their_structure(self):
        source = 'def f(a):\n\tif a:\n\t\treturn 1\n\treturn 2\n'
        self.assertEqual(fmt(source), 'def f(a):\n    if a:\n        return 1\n    return 2\n')


class Safety(unittest.TestCase):
    def test_idempotent(self):
        source = 'x = [\n  ("a",[\n\t(try_begin),\n (eq,1,1),\n    (try_end),\n]),\n]\n'
        once = fmt(source)
        self.assertEqual(fmt(once), once)

    def test_signature_ignores_whitespace_only(self):
        a = 'x = [\n("a",[(1,2)]), # c\n]\n'
        self.assertEqual(fm.signature(a), fm.signature(fmt(a)))
        self.assertNotEqual(fm.signature(a), fm.signature(a.replace("1", "3")))
