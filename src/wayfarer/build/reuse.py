"""Reuse of built assets whose recorded inputs are unchanged (docs/IMPLEMENTATION.md "Incremental builds"). Pure stdlib, no bpy.

Every asset's record holds the sha256 of its saved file and of everything that can change what its generator writes:
- shared inputs: the parameters, contracts and pure modules any generator may read, and the Blender build;
- generator files (components/ and detail/pack_*.py) whose functions ran while the asset was built, whole;
- the module-level statements (constants, classes, registrations) of the generator files those take one from, and of every pack.
A function that never ran cannot have shaped the asset, so an edit inside it leaves the record valid. The contents of a linked library are
no input: a generator only links the library's root collection by name (common.link_instance).
"""
import ast
from contextlib import contextmanager
import hashlib
import json
from pathlib import Path
import sys

RECORD = '.wayfarer-build.json'
FORMAT = 1
SOURCE = Path('src/wayfarer')
GENERATOR_DIRS = (SOURCE/'components', SOURCE/'detail')
SEARCH_DIRS = (SOURCE, SOURCE/'build', SOURCE/'components', SOURCE/'detail')
BUILD_WRITES = {'data/simulations/wf_sim_rig.json', 'data/simulations/wf_module_contracts.json',
                'data/simulations/wf_first_ignition_timeline.json'}
PLUMBING = ('build', 'common', 'reuse')
MONITOR_ID = 4


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def digest(value):
    return sha256(json.dumps(value, sort_keys=True).encode())


def is_generator(rel):
    return Path(rel).parent in GENERATOR_DIRS


def is_pack(rel):
    return Path(rel).parent == SOURCE/'detail'


def imported_names(tree):
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update(a.name.split('.')[0] for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.add(node.module.split('.')[0])
    return names


def names_used(tree):
    """{(module, name)} the file takes from other modules: name None when the module object itself is passed on."""
    aliases, used, dotted = {}, set(), set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            aliases.update({(a.asname or a.name).split('.')[0]: a.name.split('.')[0] for a in node.names})
        elif isinstance(node, ast.ImportFrom) and node.module:
            used.update((node.module.split('.')[0], None if a.name == '*' else a.name) for a in node.names)
    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id in aliases:
            used.add((aliases[node.value.id], node.attr)); dotted.add(node.value)
    used.update((aliases[n.id], None) for n in ast.walk(tree)
                if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load) and n.id in aliases and n not in dotted)
    return used


def plain_functions(tree):
    """Undecorated module functions whose name is bound once: their code matters only to an asset that runs it."""
    bound = [n.name for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))]
    bound += [a.asname or a.name for n in tree.body if isinstance(n, (ast.Import, ast.ImportFrom)) for a in n.names]
    bound += [n.id for top in tree.body if not isinstance(top, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
              for n in ast.walk(top) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)]

    return {n.name for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and not n.decorator_list and bound.count(n.name) == 1}


def module_level(tree):
    """The module's statements without its docstring and its plain functions. A decorated function counts by its decorators and signature,
    and whole when a decorator caches it: a cached call returns without running, so a trace would miss it."""
    plain = plain_functions(tree); body = tree.body[1:] if ast.get_docstring(tree) is not None else tree.body; out = []
    for node in body:
        if getattr(node, 'name', None) in plain:
            continue
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and not any('cache' in ast.unparse(d) for d in node.decorator_list):
            out.append(ast.dump(ast.Module([*node.decorator_list, node.args], [])) + node.name)
        else:
            out.append(ast.dump(node))
    return '\n'.join(out)


class Sources:
    """The code and data a build reads: the code is hashed before the build imports it, the data before it loads it."""

    def __init__(self, code_root):
        self.code_root = Path(code_root); self.tool, self.data = '', {}
        self.sha, self.level, self.imports, self.constants, self.stamps = {}, {}, {}, {}, {}
        self.index = {}
        for folder in SEARCH_DIRS:
            for path in sorted((self.code_root/folder).glob('*.py')):
                self.index.setdefault(path.stem, []).append(path)
        used, plain = {}, {}
        for path in {p for paths in self.index.values() for p in paths}:
            raw = self.read(path); rel = self.rel(path); tree = ast.parse(raw)
            self.sha[rel] = sha256(raw)
            self.imports[rel] = {self.rel(p) for name in imported_names(tree) for p in self.index.get(name, []) if p != path}
            if is_generator(rel):
                self.level[rel] = sha256(module_level(tree).encode())
                used[rel], plain[rel] = names_used(tree), plain_functions(tree)
        for rel in self.level:
            self.constants[rel] = {other for other in self.imports[rel] if other in self.level
                                   and any(module == Path(other).stem and name not in plain[other] for module, name in used[rel])}
        self.packs = sorted(rel for rel in self.sha if is_pack(rel))

    def read_data(self, data_root, tool):
        self.tool = tool; self.data = {}
        for root in dict.fromkeys((Path(data_root), self.code_root)):
            for path in sorted((root/'data').rglob('*')):
                rel = str(path.relative_to(root))
                if path.is_file() and rel not in BUILD_WRITES:
                    self.data[f'{"data" if root == Path(data_root) else "code"}:{rel}'] = sha256(self.read(path))

    def read(self, path):
        stat = path.stat(); self.stamps[path] = (stat.st_mtime_ns, stat.st_size)
        return path.read_bytes()

    def rel(self, path):
        return str(path.relative_to(self.code_root))

    def unchanged(self):
        """False once a file the build read was edited after the build started: what was built no longer describes the tree."""
        try:
            return all((p.stat().st_mtime_ns, p.stat().st_size) == stamp for p, stamp in self.stamps.items())
        except FileNotFoundError:
            return False

    def closure(self, starts, edges=None):
        edges = self.imports if edges is None else edges; seen, todo = set(), list(starts)
        while todo:
            rel = todo.pop()
            if rel not in seen:
                seen.add(rel); todo.extend(edges[rel])
        return seen

    def shared(self, entries=()):
        """What any generator may read: the data, the tool, the build's own code and the other modules a generator or `entries` reaches."""
        plumbing = {rel for rel in self.sha if Path(rel).parent == SOURCE/'build' and Path(rel).stem in PLUMBING}
        modules = self.closure([*self.level, *(rel for rel in plumbing if Path(rel).stem == 'common'), *entries]) | plumbing
        return digest([FORMAT, self.tool, self.data, {rel: self.sha[rel] for rel in modules if not is_generator(rel)}])

    def pure(self, entry):
        """Inputs of a pure computation: the data, the tool and every module `entry` reaches, packs included."""
        return digest([FORMAT, self.tool, self.data, {rel: self.sha[rel] for rel in self.closure([entry, *self.packs])}])

    def generators(self, ran):
        """{generator file: hash} an asset depends on, given the generator files whose functions ran."""
        return {rel: self.level[rel] for rel in self.closure([*ran, *self.packs], self.constants)} | {rel: self.sha[rel] for rel in ran}

    def current(self, generators):
        return all(value in (self.sha.get(rel), self.level.get(rel)) for rel, value in generators.items())


class Trace:
    """The generator files whose functions run, seen through sys.monitoring: each function reports once per asset, then costs nothing."""

    def __init__(self, sources):
        self.files = {str(sources.code_root/rel): rel for rel in sources.level}
        self.ran = set()
        monitoring = sys.monitoring
        monitoring.use_tool_id(MONITOR_ID, 'wayfarer-build')
        for event in (monitoring.events.PY_START, monitoring.events.PY_RESUME):
            monitoring.register_callback(MONITOR_ID, event, self.seen)
        monitoring.set_events(MONITOR_ID, monitoring.events.PY_START | monitoring.events.PY_RESUME)

    def seen(self, code, offset):
        rel = self.files.get(code.co_filename)
        if rel is not None and code.co_name != '<module>':
            self.ran.add(rel)
        return sys.monitoring.DISABLE

    def restart(self):
        self.ran = set(); sys.monitoring.restart_events()

    def close(self):
        sys.monitoring.set_events(MONITOR_ID, 0); sys.monitoring.free_tool_id(MONITOR_ID)


class Build:
    """The records of one asset tree. With `reuse` an output whose record is current is skipped; without it everything is built. Both write records."""

    def __init__(self, root, sources, reuse=False):
        self.root, self.sources, self.reuse = Path(root), sources, reuse
        self.shared = sources.shared()
        self.path = self.root/RECORD
        self.trace, self.import_ran = None, set()
        self.built, self.reused = [], []
        self.records = self.load()

    def load(self):
        try:
            records = json.loads(self.path.read_text())['outputs']
            return {rel: r for rel, r in records.items() if isinstance(r, dict)}
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            return {}

    @contextmanager
    def tracing(self, load_generators):
        """Trace the block; what runs while the generator modules load belongs to every asset."""
        self.trace = Trace(self.sources)
        try:
            load_generators(); self.import_ran = set(self.trace.ran)
            yield self
        finally:
            self.trace.close(); self.trace = None

    def saved(self, rel):
        """The record of an output that is still the file this build wrote, else None."""
        record = self.records.get(rel); output = self.root/rel
        return record if record and output.is_file() and record.get('output') == sha256(output.read_bytes()) else None

    def current(self, rel, inputs):
        record = self.saved(rel)
        if record is None or record.get('inputs') != inputs:
            return False
        if 'generators' not in record:
            return True
        generators = record['generators']
        return set(self.sources.packs) | self.import_ran <= set(generators) and self.sources.current(generators)

    def skip(self, rel, inputs):
        if not (self.reuse and self.current(rel, inputs)):
            return False
        self.reused.append(rel); print('WF_REUSED', rel, flush=True)
        return True

    def output(self, path, make, entries=()):
        """Build one asset with `make()`, unless its record is current. `entries`: modules it uses besides the generators."""
        rel = str(Path(path).relative_to(self.root)); inputs = self.sources.shared(entries) if entries else self.shared
        if not self.skip(rel, inputs):
            self.trace.restart(); make()
            self.save(rel, {'inputs': inputs, 'generators': self.sources.generators(self.trace.ran | self.import_ran)})

    def computed(self, path, entry, make):
        """Write one file from pure inputs with `make()`, unless its record is current."""
        rel = str(Path(path).relative_to(self.root)); inputs = self.sources.pure(entry)
        if not self.skip(rel, inputs):
            make(); self.save(rel, {'inputs': inputs})

    def save(self, rel, record):
        self.built.append(rel)
        if self.sources.unchanged():
            self.records[rel] = record | {'output': sha256((self.root/rel).read_bytes())}
        else:
            self.records.pop(rel, None)
        self.path.write_text(json.dumps({'outputs': self.records}, indent=1, sort_keys=True) + '\n')
