# ratios: loc_comments=215:6 imports_exports=9:12 calls_definitions=90:15
"""Pure syntax readers. Native meaning remains in immutable source references."""
from __future__ import annotations

import ast
import configparser
import io
import json
from pathlib import PurePosixPath
import re
import tokenize

import yaml


class InvalidSource(ValueError):
    """A detected supported input cannot be read without ambiguity."""


def unique_pairs(pairs: list) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise InvalidSource("duplicate key")
        result[key] = value
    return result


def strict_json(text: str) -> object:
    def invalid_constant(_: str) -> None:
        raise InvalidSource("non-finite JSON number")
    return json.loads(text, object_pairs_hook=unique_pairs, parse_constant=invalid_constant)


def python_json(text: str) -> dict:
    """Read an explicitly selected Python JSON extension without coercing NaN."""
    class Nonfinite:
        def __init__(self, token: str):
            self.token = token

    value = json.loads(text, object_pairs_hook=unique_pairs, parse_constant=Nonfinite)
    constants = []

    def visit(item: object, pointer: str) -> None:
        if isinstance(item, Nonfinite):
            constants.append({"pointer": pointer, "token": item.token})
        elif isinstance(item, dict):
            for key, child in item.items():
                visit(child, pointer + "/" + key.replace("~", "~0").replace("/", "~1"))
        elif isinstance(item, list):
            for index, child in enumerate(item):
                visit(child, pointer + "/" + str(index))

    visit(value, "")
    return {"root_kind": type(value).__name__, "pointer": "", "nonfinite_tokens": constants,
            "unresolved": "Python JSON extension; non-finite tokens are preserved as source syntax, not finite measurements or RFC-8259 JSON"}


def span(node: ast.AST) -> list[int]:
    return [node.lineno, node.col_offset, node.end_lineno, node.end_col_offset]


def python_source(data: bytes) -> dict:
    encoding, _ = tokenize.detect_encoding(io.BytesIO(data).readline)
    text = data.decode(encoding)
    tree = ast.parse(text, feature_version=(3, 12))
    symbols, imports, docs, dynamic = [], [], [], []

    def visit(node: ast.AST, scope: list[str], conditions: list) -> None:
        child_scope, child_conditions = scope, conditions
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            if not isinstance(node, ast.Module):
                child_scope = scope + [node.name]
                item = {"name": node.name, "scope": child_scope, "kind": type(node).__name__, "span": span(node), "conditions": conditions}
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    item["required_parameters"] = len(node.args.posonlyargs) + len(node.args.args) - len(node.args.defaults) + sum(default is None for default in node.args.kw_defaults)
                if getattr(node, "decorator_list", []):
                    item["decorators"] = [span(d) for d in node.decorator_list]
                    dynamic.append({"span": span(node), "reason": "decorator effects are not evaluated"})
                symbols.append(item)
            if ast.get_docstring(node, clean=False) is not None:
                docs.append({"scope": child_scope, "span": span(node.body[0]), "kind": "docstring"})
        if isinstance(node, (ast.If, ast.Try, ast.For, ast.While, ast.With, ast.Match, ast.FunctionDef, ast.AsyncFunctionDef)):
            child_conditions = conditions + [{"kind": type(node).__name__, "span": span(node)}]
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            imports.append({"span": span(node), "scope": scope, "conditions": conditions,
                            "module": getattr(node, "module", None), "level": getattr(node, "level", 0),
                            "names": [{"name": n.name, "asname": n.asname} for n in node.names]})
        if isinstance(node, (ast.Assign, ast.AnnAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            if any(isinstance(n, ast.Name) and n.id == "__all__" for n in targets):
                dynamic.append({"span": span(node), "reason": "export expression retained; runtime export set is unresolved"})
        for child in ast.iter_child_nodes(node):
            visit(child, child_scope, child_conditions)

    visit(tree, [], [])
    comments = ["" for _ in text.splitlines()]
    for tok in tokenize.generate_tokens(io.StringIO(text).readline):
        if tok.type == tokenize.COMMENT:
            # Inline comments are not top-level supplemental fences.
            comments[tok.start[0] - 1] = " " * tok.start[1] + tok.string
    return {"symbols": symbols, "docs": docs, "imports": imports,
            "dynamic_unresolved": dynamic, "encoding": encoding,
            "_comments": "\n".join(comments)}


def yaml_document(text: str) -> dict:
    """Compose nodes only: no object construction, alias expansion, or merge."""
    if any(isinstance(token, yaml.tokens.AliasToken) for token in yaml.scan(text)):
        raise InvalidSource("YAML aliases are unsupported")
    node = yaml.compose(text, Loader=yaml.BaseLoader)
    allowed = {"tag:yaml.org,2002:" + kind for kind in ("str", "seq", "map")}

    def inspect(current: yaml.Node | None, depth: int = 0) -> None:
        if current is None:
            return
        if depth > 100 or current.tag not in allowed:
            raise InvalidSource("unsupported YAML depth or tag")
        if isinstance(current, yaml.MappingNode):
            keys = set()
            for key, value in current.value:
                if not isinstance(key, yaml.ScalarNode) or key.value == "<<" or key.value in keys:
                    raise InvalidSource("duplicate, merged, or complex YAML key")
                keys.add(key.value)
                inspect(key, depth + 1)
                inspect(value, depth + 1)
        elif isinstance(current, yaml.SequenceNode):
            for value in current.value:
                inspect(value, depth + 1)

    inspect(node)
    return {"root_kind": type(node).__name__ if node else "empty", "pointer": "",
            "scalar_resolution": "raw syntax; no implicit YAML-1.1 boolean/date coercion"}


def lean_outline(text: str) -> dict:
    """Mask nested comments and quoted strings; collect file-local outlines only."""
    chars, i, depth, quoted = list(text), 0, 0, False
    while i < len(text):
        pair = text[i:i + 2]
        if depth:
            if pair == "/-":
                depth += 1
            elif pair == "-/":
                depth -= 1
            else:
                chars[i] = "\n" if text[i] == "\n" else " "
                i += 1
                continue
            chars[i:i + 2] = "  "
            i += 2
        elif quoted:
            chars[i] = "\n" if text[i] == "\n" else " "
            if text[i] == "\\":
                if i + 1 < len(text):
                    chars[i + 1] = "\n" if text[i + 1] == "\n" else " "
                i += 2
                continue
            if text[i] == '"':
                quoted = False
            i += 1
        elif pair == "/-":
            depth = 1
            chars[i:i + 2] = "  "
            i += 2
        elif pair == "--":
            end = text.find("\n", i)
            end = len(text) if end < 0 else end
            chars[i:end] = " " * (end - i)
            i = end
        elif text[i] == '"':
            quoted = True
            chars[i] = " "
            i += 1
        else:
            i += 1
    if depth or quoted:
        raise InvalidSource("unterminated Lean comment/string")
    items, imports = [], []
    for number, line in enumerate("".join(chars).splitlines(), 1):
        match = re.match(r"^\s*(?:(?:private|protected|noncomputable|unsafe)\s+)*(def|theorem|lemma|axiom|structure|inductive|class|abbrev)\s+([^\s:({]+)", line)
        if match:
            items.append({"kind": match[1], "name": match[2], "line": number, "scope": "file-local lexical occurrence"})
        if re.match(r"^\s*import\s", line):
            imports.append({"line": number, "modules": line.split()[1:]})
    return {"outline": items, "imports": imports,
            "unresolved": "Lean grammar extensions, resolved namespaces, types, elaboration, proof acceptance and completeness"}


def markdown(text: str) -> dict:
    headings, fence = [], None
    for number, line in enumerate(text.splitlines(), 1):
        marker = re.match(r"^ {0,3}(`{3,}|~{3,})", line)
        if marker:
            token = marker[1]
            if fence is None:
                fence = token
            elif token[0] == fence[0] and len(token) >= len(fence) and not line[marker.end():].strip():
                fence = None
            continue
        if fence is None:
            match = re.match(r"^(#{1,6})\s+", line)
            if match:
                headings.append({"line": number, "level": len(match[1])})
    return {"headings": headings, "pointer": "", "unresolved": "prose semantics and non-ATX Markdown extensions"}


def detect(path: str, data: bytes) -> str:
    suffix = PurePosixPath(path).suffix.lower()
    if suffix == ".py":
        return "python"
    if suffix == ".json" or suffix in (".yaml", ".yml") and data.lstrip().startswith((b"{", b"[")):
        return "json"
    if suffix in (".yaml", ".yml"):
        return "yaml"
    if suffix == ".lean":
        return "lean-outline"
    if suffix == ".md":
        return "markdown"
    if PurePosixPath(path).name.startswith("requirements") and suffix == ".txt":
        return "requirements"
    if suffix == ".ini":
        return "ini"
    if PurePosixPath(path).name in ("lean-toolchain", "LICENSE", ".gitignore", ".gitattributes"):
        return "text"
    return "unsupported"


def read_native(reader: str, data: bytes) -> dict:
    if reader == "python":
        return python_source(data)
    text = data.decode("utf-8")
    if reader == "json":
        value = strict_json(text)
        return {"root_kind": type(value).__name__, "pointer": "", "_value": value}
    if reader == "python-json":
        return python_json(text)
    if reader == "yaml":
        return yaml_document(text)
    if reader == "lean-outline":
        return lean_outline(text)
    if reader == "markdown":
        return markdown(text)
    if reader == "ini":
        parser = configparser.ConfigParser(interpolation=None, strict=True)
        parser.read_string(text)
        return {"sections": parser.sections(), "pointer": ""}
    if reader == "requirements":
        return {"lines": [i for i, line in enumerate(text.splitlines(), 1) if line.strip() and not line.lstrip().startswith("#")],
                "unresolved": "pip directives, markers and resolution remain raw; nothing is installed"}
    if reader == "text":
        return {"pointer": ""}
    raise InvalidSource("unsupported reader selection")
# ratios: loc_comments=215:6 imports_exports=9:12 calls_definitions=90:15
