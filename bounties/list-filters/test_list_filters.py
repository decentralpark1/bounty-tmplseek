import os
import re
import tempfile
import unittest

from tmplseek import BaseLoader, ChoiceLoader, DictLoader, FileSystemLoader


def write(root, name, text):
    path = os.path.join(root, *name.split("/"))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)
    return path


class TempDirs(unittest.TestCase):
    def tempdir(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        return os.path.realpath(holder.name)


NAMES = [
    "_base.html",
    "admin/deep/audit.html",
    "admin/users.html",
    "drafts.txt",
    "index.html",
    "notes.txt",
    "page.html.bak",
]


class ListFilters(TempDirs):
    def loader(self):
        root = self.tempdir()
        for name in NAMES:
            write(root, name, "source of " + name)
        return FileSystemLoader(root)

    def test_no_rules_changes_nothing(self):
        loader = self.loader()
        self.assertEqual(loader.list_templates(), NAMES)
        self.assertIsNone(loader.clear_filters())
        self.assertEqual(loader.list_templates(), NAMES)

    def test_glob_rules_match_the_whole_name(self):
        loader = self.loader()
        self.assertIsNone(loader.add_filter("*.txt"))
        self.assertEqual(loader.list_templates(), [n for n in NAMES if not n.endswith(".txt")])
        loader.clear_filters()
        loader.add_filter("admin/*")
        self.assertEqual(
            loader.list_templates(),
            ["_base.html", "drafts.txt", "index.html", "notes.txt", "page.html.bak"],
        )

    def test_regex_rules(self):
        loader = self.loader()
        loader.add_filter(re.compile(r"\.bak$"))
        self.assertEqual(loader.list_templates(), [n for n in NAMES if not n.endswith(".bak")])

    def test_callable_rules(self):
        loader = self.loader()
        loader.add_filter(lambda name: name.startswith("_"))
        self.assertEqual(loader.list_templates(), [n for n in NAMES if not n.startswith("_")])

    def test_invalid_rule_type(self):
        loader = self.loader()
        with self.assertRaises(TypeError):
            loader.add_filter(123)

    def test_dict_loader_filters(self):
        d = {n: "content" for n in NAMES}
        loader = DictLoader(d)
        loader.add_filter("*.txt")
        self.assertEqual(loader.list_templates(), [n for n in NAMES if not n.endswith(".txt")])

    def test_choice_loader_filters(self):
        loader1 = DictLoader({"a.html": "1", "b.txt": "2"})
        loader2 = DictLoader({"b.txt": "3", "c.html": "4"})
        choice = ChoiceLoader([loader1, loader2])
        loader1.add_filter("*.txt")
        choice.add_filter("c.html")
        self.assertEqual(choice.list_templates(), ["a.html"])

    def test_rules_do_not_affect_get_source_or_load(self):
        loader = self.loader()
        loader.add_filter("index.html")
        self.assertEqual(loader.get_source("index.html"), "source of index.html")
        self.assertEqual(loader.load("index.html"), "source of index.html")

    def test_subclass_without_base_init(self):
        class CustomLoader(BaseLoader):
            def __init__(self):
                pass
            def list_templates(self):
                return NAMES
            def get_source(self, name):
                return "custom"

        cl = CustomLoader()
        cl.add_filter("index.html")
        self.assertIsNone(cl.clear_filters())
        self.assertEqual(cl.list_templates(), NAMES)
