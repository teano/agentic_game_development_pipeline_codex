"""Static adapters. Names and literal references are hints, not runtime resolution."""

import ast
import json
import re
from functools import lru_cache
from pathlib import PurePosixPath

CODE = {".cs", ".py", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs"}
UNITY = {
    ".prefab",
    ".unity",
    ".asset",
    ".mat",
    ".anim",
    ".controller",
    ".overridecontroller",
    ".playable",
    ".spriteatlas",
    ".terrainlayer",
}
CONFIG = {
    ".json",
    ".yaml",
    ".yml",
    ".toml",
    ".asmdef",
    ".asmref",
    ".uxml",
    ".uss",
    ".html",
    ".css",
    ".shader",
    ".gd",
    ".tscn",
    ".tres",
    ".lua",
    ".xml",
}
TEXT = CODE | UNITY | CONFIG | {".meta", ".md"}
MEDIA = {
    ".png",
    ".jpg",
    ".jpeg",
    ".tga",
    ".psd",
    ".svg",
    ".fbx",
    ".glb",
    ".obj",
    ".wav",
    ".ogg",
    ".mp3",
    ".ttf",
    ".otf",
    ".webp",
    ".atlas",
    ".bytes",
}
SUPPORTED = TEXT | MEDIA
TYPES = {
    "class_declaration",
    "interface_declaration",
    "record_declaration",
    "enum_declaration",
    "struct_declaration",
    "type_alias_declaration",
    "class_definition",
    "delegate_declaration",
    "abstract_class_declaration",
}
MEMBERS = {
    "method_declaration",
    "constructor_declaration",
    "property_declaration",
    "event_declaration",
    "function_declaration",
    "function_definition",
    "method_definition",
    "method_signature",
    "public_field_definition",
}
GUID = re.compile(r"\bguid:\s*([0-9a-fA-F]{32})\b")
LOAD = re.compile(
    r"\b(Resources\.Load(?:All|Async)?|Addressables\.LoadAssetAsync|load|preload)"
    r'(?:<[^>\n]*>)?\s*\(\s*["\x27]([^"\x27\r\n]+)["\x27]\s*[,)]'
)
LOCAL = re.compile(r"(?:^\s*(?:-\s*)?)([\w.]+):\s*\{fileID:\s*(-?\d+)\s*\}")
HEADER = re.compile(r"^--- !u!\d+ &(-?\d+)")


@lru_cache(maxsize=6)
def parser(lang):
    import tree_sitter as ts

    if lang == "cs":
        import tree_sitter_c_sharp as impl

        language = impl.language()
    elif lang == "js":
        import tree_sitter_javascript as impl

        language = impl.language()
    else:
        import tree_sitter_typescript as impl

        language = impl.language_tsx() if lang == "tsx" else impl.language_typescript()
    return ts.Parser(ts.Language(language))


def declaration(node, raw, owner, name, kind):
    body = node.child_by_field_name("body") or node.child_by_field_name("accessors")
    stop = body.start_byte if body else node.end_byte
    header = raw[node.start_byte : min(stop, node.start_byte + 500)].decode("utf8", "ignore")
    signature = " ".join(header.split("=>")[0].split())[:190]
    return (
        owner,
        name,
        kind,
        node.start_point.row + 1,
        node.end_point.row + 1,
        node.start_byte,
        node.end_byte,
        signature,
    )


def declarations(raw, ext, links):
    syntax = parser(ext[1:] if ext in {".cs", ".ts", ".tsx"} else "js").parse(raw)
    nodes = syntax.root_node.named_children
    scope = next(
        (
            n.child_by_field_name("name")
            for n in nodes
            if n.type == "file_scoped_namespace_declaration"
        ),
        None,
    )
    stack = [(syntax.root_node, scope.text.decode() if scope else "")]
    items = []
    terms = set()
    while stack:
        node, owner = stack.pop()
        kind = node.type
        ident = node.child_by_field_name("name")
        name = ident.text.decode() if ident else ""
        if ext != ".cs":
            imported = None
            if kind in {"import_statement", "export_statement"}:
                imported = node.child_by_field_name("source")
            elif kind == "call_expression":
                func = node.child_by_field_name("function")
                args = node.child_by_field_name("arguments")
                if (
                    func
                    and func.text in {b"require", b"import"}
                    and args
                    and args.named_child_count
                ):
                    imported = args.named_children[0]
            if imported and imported.type == "string":
                ref = imported.text[1:-1].decode()
                if ref.startswith("."):
                    links.append(["import", ref, imported.start_point.row + 1])
        if kind in {"identifier", "type_identifier"}:
            token = node.text.decode()
            if token and token[0].isupper():
                terms.add((token, node.start_point.row + 1))
        if name and kind == "namespace_declaration":
            owner = ".".join(filter(None, (owner, name)))
        elif name and kind in TYPES:
            arity = next(
                (
                    child.named_child_count
                    for child in node.named_children
                    if child.type == "type_parameter_list"
                ),
                0,
            )
            full = name + ("~" + str(arity) if arity else "")
            owner = ".".join(filter(None, (owner, full)))
            items.append(declaration(node, raw, owner, name, "type"))
        elif name and kind in MEMBERS:
            items.append(declaration(node, raw, owner, name, kind.split("_")[0]))
        elif name and kind == "variable_declarator":
            value = node.child_by_field_name("value")
            parent = node.parent.parent if node.parent else None
            if value and value.type in ("arrow_function", "function_expression"):
                items.append(declaration(node, raw, owner, name, "function"))
            elif parent and parent.type in ("field_declaration", "event_field_declaration"):
                shared = (
                    sum(c.type == "variable_declarator" for c in node.parent.named_children) > 1
                )
                items.append(
                    declaration(
                        node if shared else parent,
                        raw,
                        owner,
                        name,
                        "field_part" if shared else "field",
                    )
                )
        stack.extend((child, owner) for child in reversed(node.named_children))
    return items, sorted(terms, key=lambda x: x[1]), syntax.root_node.has_error


def python_declarations(raw, text):
    tree = ast.parse(text)
    starts = [len(raw) - len(text.encode())]
    for line in raw[starts[0] :].splitlines(keepends=True):
        starts.append(starts[-1] + len(line))
    items, terms, imports = [], [], []
    stack = [(tree, "")]
    while stack:
        node, owner = stack.pop()
        if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            typ = isinstance(node, ast.ClassDef)
            if typ:
                owner = ".".join(filter(None, (owner, node.name)))
            a, b = (
                starts[node.lineno - 1] + node.col_offset,
                starts[node.end_lineno - 1] + node.end_col_offset,
            )
            items.append(
                (
                    owner,
                    node.name,
                    "type" if typ else "function",
                    node.lineno,
                    node.end_lineno,
                    a,
                    b,
                    raw[a:b].splitlines()[0].decode()[:190],
                )
            )
        if isinstance(node, ast.ImportFrom):
            if node.module:
                prefix = "." * node.level + node.module
                imports.append(["python", prefix, node.lineno])
                imports.extend(
                    ["python_submodule_hint", prefix + "." + alias.name, node.lineno]
                    for alias in node.names
                    if alias.name != "*"
                )
            else:
                imports.extend(
                    ["python", "." * node.level + alias.name, node.lineno] for alias in node.names
                )
        if isinstance(node, ast.Import):
            imports.extend(["python", a.name, node.lineno] for a in node.names)
        if isinstance(node, ast.Name) and node.id[0].isupper():
            terms.append((node.id, node.lineno))
        stack.extend((c, owner) for c in ast.iter_child_nodes(node))
    return items, terms, imports


def parse(path, raw):
    ext = PurePosixPath(path).suffix.lower()
    text = raw.decode("utf-8-sig")
    if "\x00" in text:
        raise ValueError("binary")
    info = {"links": []}
    links = info["links"]
    items, terms, warning = [], [], ""
    if ext == ".meta":
        m = re.search(r"^guid:\s*([a-fA-F0-9]{32})\b", text, re.M)
        if m:
            info["guid"] = m[1].lower()
        return items, info, warning
    if ext in {".asmdef", ".asmref"}:
        obj = json.loads(text)
        if not isinstance(obj, dict):
            raise ValueError("assembly format")
        name = obj.get("name" if ext == ".asmdef" else "reference")
        if not isinstance(name, str) or not name:
            raise ValueError("missing assembly")
        info["assembly"] = name
        refs = obj.get("references", []) if ext == ".asmdef" else [name]
        if not isinstance(refs, list) or not all(isinstance(s, str) for s in refs):
            raise ValueError("invalid assembly references")
        links.extend(["assembly", ref, 0] for ref in refs)
    if ext == ".py":
        items, terms, imports = python_declarations(raw, text)
        links.extend(imports)
    elif ext in CODE:
        items, terms, error = declarations(raw, ext, links)
        if error:
            warning = "syntax tree incomplete"
    if ext == ".md":
        info["title"] = next(
            (x.lstrip("# ").strip()[:100] for x in text.splitlines() if x.startswith("# ")), ""
        )
        return items, info, warning
    first = {}
    for term, line in terms:
        first.setdefault(term, line)
    links.extend(["type_hint", name, line] for name, line in first.items())
    local, objects = [], {}
    obj_id = ""
    for i, line in enumerate(text.splitlines(), 1):
        if ext in UNITY:
            if m := HEADER.match(line):
                obj_id = m[1]
                objects[obj_id] = {"line": i}
            if obj_id and line.startswith("  m_Name:"):
                objects[obj_id]["name"] = line.split(":", 1)[1].strip()[:80]
            if (m := LOCAL.match(line)) and m[2] != "0":
                local.append([obj_id, m[1], m[2], i])
            elif (m := re.match(r"^\s*-\s*\{fileID:\s*(-?\d+)\s*\}", line)) and m[1] != "0":
                local.append([obj_id, "[]", m[1], i])
        if ext in UNITY or ext in CONFIG:
            for m in GUID.finditer(line):
                if int(m[1], 16):
                    label = line.split(":", 1)[0].strip()[:72]
                    links.append(
                        ["serialized", m[1].lower(), i, (f"#{obj_id} " if obj_id else "") + label]
                    )
        if ext in CODE or ext in {".gd", ".lua"}:
            for m in LOAD.finditer(line):
                links.append(["resource_hint", m[2], i, m[1]])
        if ext in {".tscn", ".tres", ".gd"}:
            links.extend(["resource_hint", m, i] for m in re.findall(r'"(res://[^"]+)"', line))
        if ext in {".css", ".html", ".uxml", ".uss"}:
            links.extend(
                ["import", m, i]
                for m in re.findall(r"""(?:src=|href=|url\()\s*["']?([^\s:)"'#?]+)""", line)
            )
    if objects:
        info.update(objects=objects, local=local)
    return items, info, warning
