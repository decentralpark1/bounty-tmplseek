import fnmatch
import re


class BaseLoader:
    def __init__(self):
        self._filters = []

    def add_filter(self, rule):
        if isinstance(rule, str) or isinstance(rule, re.Pattern) or callable(rule):
            if not hasattr(self, "_filters"):
                self._filters = []
            self._filters.append(rule)
            return None
        raise TypeError("Rule must be a str glob, compiled regex, or callable")

    def clear_filters(self):
        if not hasattr(self, "_filters"):
            self._filters = []
        else:
            self._filters.clear()
        return None

    def _is_hidden(self, name):
        if not hasattr(self, "_filters"):
            return False
        for rule in self._filters:
            if isinstance(rule, str):
                if fnmatch.fnmatchcase(name, rule):
                    return True
            elif isinstance(rule, re.Pattern):
                if rule.search(name):
                    return True
            elif callable(rule):
                if rule(name):
                    return True
        return False

    def list_templates(self):
        raise NotImplementedError

    def get_source(self, name):
        raise NotImplementedError

    def load(self, name):
        return self.get_source(name)


class FileSystemLoader(BaseLoader):
    def __init__(self, search_path):
        super().__init__()
        if isinstance(search_path, (str, bytes)):
            self.search_paths = [str(search_path)]
        else:
            self.search_paths = [str(p) for p in search_path]

    def list_templates(self):
        import os
        seen = set()
        results = []
        for base in self.search_paths:
            if not os.path.exists(base) or not os.path.isdir(base):
                continue
            for root, dirs, files in os.walk(base):
                for file in files:
                    full_path = os.path.join(root, file)
                    rel_path = os.path.relpath(full_path, base)
                    name = rel_path.replace(os.sep, "/")
                    if name not in seen:
                        seen.add(name)
                        if not self._is_hidden(name):
                            results.append(name)
        return sorted(results)

    def get_source(self, name):
        import os
        for base in self.search_paths:
            full_path = os.path.join(base, *name.split("/"))
            if os.path.isfile(full_path):
                with open(full_path, "r", encoding="utf-8") as f:
                    return f.read()
        raise FileNotFoundError(f"Template not found: {name}")


class DictLoader(BaseLoader):
    def __init__(self, mapping):
        super().__init__()
        self.mapping = dict(mapping)

    def list_templates(self):
        results = []
        for name in sorted(self.mapping.keys()):
            if not self._is_hidden(name):
                results.append(name)
        return results

    def get_source(self, name):
        if name in self.mapping:
            return self.mapping[name]
        raise FileNotFoundError(f"Template not found: {name}")


class ChoiceLoader(BaseLoader):
    def __init__(self, loaders):
        super().__init__()
        self.loaders = list(loaders)

    def list_templates(self):
        seen = set()
        combined = []
        for loader in self.loaders:
            for name in loader.list_templates():
                if name not in seen:
                    seen.add(name)
                    combined.append(name)
        
        results = []
        for name in combined:
            if not self._is_hidden(name):
                results.append(name)
        return results

    def get_source(self, name):
        for loader in self.loaders:
            try:
                return loader.get_source(name)
            except FileNotFoundError:
                continue
        raise FileNotFoundError(f"Template not found: {name}")
