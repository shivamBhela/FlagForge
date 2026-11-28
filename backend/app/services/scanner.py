import ast
import asyncio
import io
import re
import stat
import uuid
import logging
import urllib.parse
import urllib.request
import urllib.error
import zipfile
from pathlib import PurePosixPath
from typing import List, Dict, Any, Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.code_intelligence import (
    Repository,
    Scan,
    ScanStatus,
    FlagReference,
    ReferenceStatus,
)
from app.models.feature_flag import FeatureFlag

logger = logging.getLogger("code-scanner")

ARCHIVE_REDIRECT_HOSTS = {"github.com", "codeload.github.com", "api.github.com"}
MAX_REPOSITORY_BYTES = 50 * 1024 * 1024  # 50 MB
MAX_FILE_BYTES = 1024 * 1024  # 1 MB
MAX_FILE_COUNT = 1000
MAX_ARCHIVE_ENTRY_COUNT = 10000
MAX_COMPRESSION_RATIO = 200
SCANNABLE_EXTENSIONS = {".py", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs"}
IGNORED_DIR_NAMES = {
    ".git",
    "node_modules",
    "__pycache__",
    ".venv",
    "venv",
    "dist",
    "build",
    ".next",
    ".turbo",
    ".cache",
    ".pytest_cache",
}


class _NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Let the scanner validate each archive redirect before following it."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def strip_comments_preserving_lines(content: str) -> str:
    """Blank JavaScript/TypeScript comments without touching quoted text."""
    chars = list(content)
    i = 0
    quote: Optional[str] = None
    while i < len(content):
        ch = content[i]
        if quote:
            if ch == "\\":
                i += 2
                continue
            if ch == quote:
                quote = None
            i += 1
            continue
        if ch in ("'", '"', "`"):
            quote = ch
            i += 1
            continue
        if ch == "/" and i + 1 < len(content) and content[i + 1] == "/":
            end = content.find("\n", i + 2)
            end = len(content) if end < 0 else end
            for pos in range(i, end):
                chars[pos] = " "
            i = end
            continue
        if ch == "/" and i + 1 < len(content) and content[i + 1] == "*":
            end = content.find("*/", i + 2)
            end = len(content) if end < 0 else end + 2
            for pos in range(i, end):
                if content[pos] != "\n":
                    chars[pos] = " "
            i = end
            continue
        i += 1
    return "".join(chars)


def _js_tokens(source: str) -> list[dict[str, Any]]:
    """Tokenize the syntax needed by the scanner while preserving source locations."""
    tokens: list[dict[str, Any]] = []
    i = 0
    line = 1
    n = len(source)
    while i < n:
        ch = source[i]
        if ch.isspace():
            if ch == "\n":
                line += 1
            i += 1
            continue
        if ch == "/" and i + 1 < n and source[i + 1] == "/":
            end = source.find("\n", i + 2)
            i = n if end < 0 else end
            continue
        if ch == "/" and i + 1 < n and source[i + 1] == "*":
            end = source.find("*/", i + 2)
            end = n if end < 0 else end + 2
            line += source[i:end].count("\n")
            i = end
            continue
        start, token_line = i, line
        if ch in ("'", '"', "`"):
            quote = ch
            i += 1
            while i < n:
                if source[i] == "\\":
                    if i + 1 < n and source[i + 1] == "\n":
                        line += 1
                    i += 2
                    continue
                if source[i] == quote:
                    i += 1
                    break
                if source[i] == "\n":
                    line += 1
                i += 1
            raw = source[start:i]
            inner = raw[1:-1] if len(raw) >= 2 and raw[-1] == quote else raw[1:]
            value = re.sub(r"\\([\\'\"`])", r"\1", inner)
            tokens.append({"kind": "template" if quote == "`" else "string", "value": value, "line": token_line, "start": start, "end": i})
            continue
        if ch.isalpha() or ch in "_$":
            i += 1
            while i < n and (source[i].isalnum() or source[i] in "_$"):
                i += 1
            tokens.append({"kind": "identifier", "value": source[start:i], "line": token_line, "start": start, "end": i})
            continue
        if source.startswith("?.", i) or source.startswith("=>", i):
            i += 2
            tokens.append({"kind": "punct", "value": source[start:i], "line": token_line, "start": start, "end": i})
            continue
        i += 1
        tokens.append({"kind": "punct", "value": ch, "line": token_line, "start": start, "end": i})
    return tokens


def _matching_token(tokens: list[dict[str, Any]], opening: int, left: str, right: str) -> Optional[int]:
    depth = 0
    for index in range(opening, len(tokens)):
        value = tokens[index]["value"]
        if value == left:
            depth += 1
        elif value == right:
            depth -= 1
            if depth == 0:
                return index
    return None


def _split_top_level(tokens: list[dict[str, Any]]) -> list[list[dict[str, Any]]]:
    parts: list[list[dict[str, Any]]] = []
    start = 0
    depth = {"(": 0, "[": 0, "{": 0}
    pairs = {")": "(", "]": "[", "}": "{"}
    for index, token in enumerate(tokens):
        value = token["value"]
        if value in depth:
            depth[value] += 1
        elif value in pairs:
            depth[pairs[value]] = max(0, depth[pairs[value]] - 1)
        elif value == "," and not any(depth.values()):
            parts.append(tokens[start:index])
            start = index + 1
    parts.append(tokens[start:])
    return parts


class CodeScanner:
    """Language-aware AST and lexical static scanner for Python and TypeScript/JavaScript."""

    def __init__(self, db: AsyncSession, organization_id: uuid.UUID):
        self.db = db
        self.organization_id = organization_id

    @staticmethod
    def validate_public_github_repository_url(repository_url: str) -> tuple[str, str]:
        """Validate and return the owner/repository from a supported GitHub URL."""
        try:
            parsed = urllib.parse.urlsplit(repository_url)
            port = parsed.port
        except (TypeError, ValueError) as exc:
            raise ValueError("Repository URL is malformed.") from exc
        if (
            parsed.scheme != "https"
            or parsed.hostname != "github.com"
            or parsed.username
            or parsed.password
            or port not in (None, 443)
            or parsed.query
            or parsed.fragment
        ):
            raise ValueError("Repository URL must be an https://github.com/OWNER/REPOSITORY URL.")

        path = parsed.path[:-1] if parsed.path.endswith("/") else parsed.path
        parts = path.removeprefix("/").split("/")
        if len(parts) != 2 or not all(parts):
            raise ValueError("Repository URL must contain exactly an owner and repository path.")
        owner, repo = (urllib.parse.unquote(part) for part in parts)
        repo = repo.removesuffix(".git")
        if not re.fullmatch(r"[A-Za-z0-9_.-]+", owner) or not re.fullmatch(r"[A-Za-z0-9_.-]+", repo):
            raise ValueError("Repository URL contains an invalid owner or repository name.")
        return owner, repo

    @staticmethod
    def fetch_public_github_zip(repository_url: str, ref: Optional[str] = None, github_token: Optional[str] = None) -> bytes:
        """Securely downloads a GitHub repository source zipball.

        Enforces:
        - Strict https scheme and github.com host validation
        - Safe redirect host whitelist
        - Download size limit (50 MB)
        - Optional organization-scoped GitHub token; never reads process-wide credentials
        """
        owner, repo = CodeScanner.validate_public_github_repository_url(repository_url)

        target_ref = ref.strip() if ref and ref.strip() and ref.strip() != "HEAD" else "main"
        if len(target_ref) > 255 or any(ord(char) < 32 or ord(char) == 127 for char in target_ref):
            raise ValueError("Git reference is invalid or too long.")
        url = (
            f"https://api.github.com/repos/{urllib.parse.quote(owner, safe='')}/"
            f"{urllib.parse.quote(repo, safe='')}/zipball/{urllib.parse.quote(target_ref, safe='')}"
        )
        base_headers = {
            "Accept": "application/vnd.github+json",
            "User-Agent": "FlagForge/0.1.0",
        }
        token = github_token
        current_url = url
        opener = urllib.request.build_opener(_NoRedirectHandler())
        try:
            for _ in range(6):
                parsed_url = urllib.parse.urlsplit(current_url)
                if (
                    parsed_url.scheme != "https"
                    or parsed_url.hostname not in ARCHIVE_REDIRECT_HOSTS
                    or parsed_url.username
                    or parsed_url.password
                    or parsed_url.port not in (None, 443)
                ):
                    raise ValueError("GitHub archive redirected to an unapproved destination.")
                headers = dict(base_headers)
                # Never forward the user's token from the GitHub API to codeload.
                if token and parsed_url.hostname == "api.github.com":
                    headers["Authorization"] = f"Bearer {token}"
                req = urllib.request.Request(current_url, headers=headers)
                try:
                    response = opener.open(req, timeout=30)
                except urllib.error.HTTPError as exc:
                    if exc.code in (301, 302, 303, 307, 308):
                        location = exc.headers.get("Location")
                        if not location:
                            raise ValueError("GitHub archive redirect did not include a destination.") from exc
                        next_url = urllib.parse.urljoin(current_url, location)
                        next_parsed = urllib.parse.urlsplit(next_url)
                        if (
                            next_parsed.scheme != "https"
                            or next_parsed.hostname not in ARCHIVE_REDIRECT_HOSTS
                            or next_parsed.username
                            or next_parsed.password
                            or next_parsed.port not in (None, 443)
                        ):
                            raise ValueError("GitHub archive redirected to an unapproved destination.") from exc
                        current_url = next_url
                        continue
                    if exc.code in (401, 403):
                        raise ValueError("GitHub denied repository access. For a private repository, connect this exact repository to the organization through its GitHub integration with Contents: read permission.") from exc
                    if exc.code == 404:
                        raise ValueError(f"GitHub repository {owner}/{repo} (ref: {target_ref}) was not found or is inaccessible. Private repositories require a matching organization-scoped GitHub connection.") from exc
                    raise ValueError(f"GitHub archive request failed with HTTP {exc.code}.") from exc

                with response:
                    length_header = response.headers.get("Content-Length", "0") or "0"
                    try:
                        length = int(length_header)
                    except ValueError as exc:
                        raise ValueError("GitHub archive returned an invalid content length.") from exc
                    if length < 0 or length > MAX_REPOSITORY_BYTES:
                        raise ValueError(f"GitHub archive exceeds {MAX_REPOSITORY_BYTES // (1024 * 1024)} MB download limit.")
                    data = response.read(MAX_REPOSITORY_BYTES + 1)
                    if len(data) > MAX_REPOSITORY_BYTES:
                        raise ValueError(f"GitHub archive exceeds {MAX_REPOSITORY_BYTES // (1024 * 1024)} MB download limit.")
                    return data
            raise ValueError("GitHub archive exceeded the redirect limit.")
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise ValueError("Could not download GitHub repository archive due to a network error or timeout.") from exc

    @staticmethod
    def extract_source_files_from_zip(data: bytes) -> Dict[str, str]:
        """Safely extracts scannable source code files from a zipball archive in-memory.

        Protects against:
        - Zip traversal (Zip Slip) attacks
        - Archive zip bombs (max total uncompressed size)
        - Binary files, symlinks, and ignored folders (.git, node_modules, etc.)
        - Individual file size limits
        """
        source_files: Dict[str, str] = {}
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as archive:
                entries = archive.infolist()
                if len(entries) > MAX_ARCHIVE_ENTRY_COUNT:
                    raise ValueError(f"Archive contains more than {MAX_ARCHIVE_ENTRY_COUNT} entries.")
                total_uncompressed = sum(info.file_size for info in entries)
                if total_uncompressed > MAX_REPOSITORY_BYTES:
                    raise ValueError(f"Expanded archive exceeds {MAX_REPOSITORY_BYTES // (1024 * 1024)} MB limit.")

                file_count = 0
                for info in entries:
                    # Reject symlinks (mode attribute check)
                    mode = info.external_attr >> 16
                    if stat.S_ISLNK(mode):
                        continue

                    member = PurePosixPath(info.filename)
                    if member.is_absolute() or ".." in member.parts or info.is_dir():
                        continue

                    # GitHub zipball archives have a top-level directory: owner-repo-sha/...
                    if len(member.parts) < 2:
                        continue

                    rel_parts = member.parts[1:]
                    # Check ignored directories
                    if any(part in IGNORED_DIR_NAMES for part in rel_parts):
                        continue

                    rel_path = "/".join(rel_parts)
                    ext = PurePosixPath(rel_path).suffix.lower()
                    if ext not in SCANNABLE_EXTENSIONS:
                        continue

                    if info.file_size > MAX_FILE_BYTES:
                        raise ValueError(f"Source file {rel_path} exceeds the {MAX_FILE_BYTES // 1024} KB file limit.")

                    file_count += 1
                    if file_count > MAX_FILE_COUNT:
                        raise ValueError(f"Archive contains more than {MAX_FILE_COUNT} scannable source files.")

                    if info.compress_size == 0 and info.file_size > 0:
                        raise ValueError("Archive contains a suspicious compressed source entry.")
                    if info.compress_size > 0 and info.file_size / info.compress_size > MAX_COMPRESSION_RATIO:
                        raise ValueError("Archive source entry exceeds the compression-ratio limit.")

                    raw = archive.read(info)
                    try:
                        content = raw.decode("utf-8-sig")
                    except UnicodeDecodeError:
                        continue
                    if "\x00" in content:
                        continue

                    source_files[rel_path] = content

        except (zipfile.BadZipFile, zipfile.LargeZipFile, RuntimeError, OSError) as exc:
            raise ValueError("The downloaded repository archive was not a valid ZIP file.") from exc

        return source_files

    @staticmethod
    def extract_archive_commit_sha(data: bytes) -> Optional[str]:
        """Read the commit hash GitHub includes in its zipball root directory."""
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as archive:
                for info in archive.infolist():
                    first_component = PurePosixPath(info.filename).parts[0] if info.filename else ""
                    match = re.search(r"-([0-9a-f]{7,40})$", first_component, flags=re.IGNORECASE)
                    if match:
                        return match.group(1).lower()
        except (zipfile.BadZipFile, zipfile.LargeZipFile, OSError):
            return None
        return None

    def scan_python_content(self, content: str, file_path: str) -> List[Dict[str, Any]]:
        """Parse Python with AST and track actual Flagsmith clients and flag containers."""
        findings = []
        try:
            tree = ast.parse(content, filename=file_path)
        except SyntaxError as e:
            logger.warning("Python syntax error in %s: %s; skipping unparseable file.", file_path, e)
            return findings

        lines = content.splitlines()
        client_names: set[str] = {"flagsmith"}
        client_attributes: set[str] = set()
        constructor_names: set[str] = set()
        direct_function_aliases: set[str] = set()
        factory_function_aliases: set[str] = set()
        client_methods = {"has_feature", "is_feature_enabled", "is_enabled", "get_feature_value", "feature_state"}
        container_factories = {"get_environment_flags", "get_identity_flags"}

        for item in ast.walk(tree):
            if isinstance(item, ast.Import):
                for imported in item.names:
                    if imported.name == "flagsmith" or imported.name.startswith("flagsmith."):
                        client_names.add(imported.asname or imported.name.split(".")[0])
            elif isinstance(item, ast.ImportFrom) and (item.module or "").startswith("flagsmith"):
                for imported in item.names:
                    alias = imported.asname or imported.name
                    if imported.name in {"Flagsmith", "FlagsmithClient", "FlagsmithEnvironment"}:
                        constructor_names.add(alias)
                    elif imported.name in {"has_feature", "is_feature_enabled", "get_feature_value"}:
                        direct_function_aliases.add(alias)
                    elif imported.name in container_factories:
                        factory_function_aliases.add(alias)

        def expression_key(expr: ast.AST) -> Optional[str]:
            if isinstance(expr, ast.Name):
                return expr.id
            if isinstance(expr, ast.Attribute):
                try:
                    return ast.unparse(expr)
                except (AttributeError, ValueError):
                    return None
            return None

        def is_client_expression(expr: ast.AST) -> bool:
            if isinstance(expr, ast.Name):
                return expr.id in client_names
            if isinstance(expr, ast.Attribute):
                key = expression_key(expr)
                return key in client_attributes if key else False
            return False

        def add_client_target(target: ast.AST) -> bool:
            key = expression_key(target)
            if not key:
                return False
            if isinstance(target, ast.Name):
                before = len(client_names)
                client_names.add(key)
                return len(client_names) != before
            if isinstance(target, ast.Attribute):
                before = len(client_attributes)
                client_attributes.add(key)
                return len(client_attributes) != before
            return False

        def called_constructor(call: ast.Call) -> bool:
            func = call.func
            if isinstance(func, ast.Name):
                return func.id in constructor_names
            return (
                isinstance(func, ast.Attribute)
                and func.attr in {"Flagsmith", "FlagsmithClient", "FlagsmithEnvironment"}
                and is_client_expression(func.value)
            )

        assignments = [item for item in ast.walk(tree) if isinstance(item, (ast.Assign, ast.AnnAssign))]
        changed = True
        while changed:
            changed = False
            for item in assignments:
                value = item.value
                targets = item.targets if isinstance(item, ast.Assign) else [item.target]
                is_client_value = False
                if isinstance(value, ast.Call):
                    func = value.func
                    is_client_value = called_constructor(value) or (
                        isinstance(func, ast.Attribute)
                        and func.attr in container_factories
                        and is_client_expression(func.value)
                    ) or (
                        isinstance(func, ast.Name)
                        and func.id in factory_function_aliases
                    )
                elif isinstance(value, (ast.Name, ast.Attribute)):
                    is_client_value = is_client_expression(value)
                if is_client_value:
                    for target in targets:
                        changed = add_client_target(target) or changed

        class FlagVisitor(ast.NodeVisitor):
            def __init__(self):
                self.current_scope = None

            def visit_FunctionDef(self, node):
                previous = self.current_scope
                self.current_scope = node.name
                self.generic_visit(node)
                self.current_scope = previous

            def visit_AsyncFunctionDef(self, node):
                self.visit_FunctionDef(node)

            def visit_ClassDef(self, node):
                previous = self.current_scope
                self.current_scope = node.name
                self.generic_visit(node)
                self.current_scope = previous

            def visit_Call(self, node):
                flag_key = None
                confidence = 1.0
                if isinstance(node.func, ast.Attribute):
                    if node.func.attr in client_methods and is_client_expression(node.func.value) and node.args:
                        first_arg = node.args[0]
                        if isinstance(first_arg, ast.Constant) and isinstance(first_arg.value, str):
                            flag_key = first_arg.value
                        else:
                            confidence = 0.5
                elif isinstance(node.func, ast.Name) and node.func.id in direct_function_aliases and node.args:
                    first_arg = node.args[0]
                    if isinstance(first_arg, ast.Constant) and isinstance(first_arg.value, str):
                        flag_key = first_arg.value
                    else:
                        confidence = 0.5
                if flag_key is not None or confidence < 1.0:
                    line_number = getattr(node, "lineno", 1)
                    snippet = lines[line_number - 1].strip() if 0 < line_number <= len(lines) else ""
                    findings.append({
                        "flag_key": flag_key or "[dynamic_reference]",
                        "file_path": file_path,
                        "line_number": line_number,
                        "symbol_name": self.current_scope or "module_scope",
                        "parser_confidence": confidence,
                        "evidence_snippet": snippet,
                    })
                self.generic_visit(node)

        FlagVisitor().visit(tree)
        return findings

    def scan_regex_content(self, content: str, file_path: str) -> List[Dict[str, Any]]:
        """Detect supported JavaScript/TypeScript SDK calls from tokens, not line regexes."""
        tokens = _js_tokens(content)
        if not tokens:
            return []
        lines = content.splitlines()
        findings: list[dict[str, Any]] = []
        receivers = {"flagsmith"}
        constructors: set[str] = set()
        direct_functions: set[str] = set()
        hooks: set[str] = set()

        for index, token in enumerate(tokens):
            if token["value"] != "import":
                continue
            end = index + 1
            while end < len(tokens) and tokens[end]["value"] not in {";", "from"}:
                end += 1
            if end >= len(tokens) or tokens[end]["value"] != "from" or end + 1 >= len(tokens):
                continue
            module = tokens[end + 1]
            if module["kind"] != "string" or "flagsmith" not in module["value"].lower():
                continue
            clause = tokens[index + 1:end]
            brace_at = next((i for i, item in enumerate(clause) if item["value"] == "{"), len(clause))
            default_clause = clause[:brace_at]
            names = [item["value"] for item in default_clause if item["kind"] == "identifier" and item["value"] not in {"as", "type"}]
            if len(names) == 1:
                receivers.add(names[0])
            elif len(names) >= 2 and names[0] == "*":
                receivers.add(names[-1])
            if brace_at < len(clause):
                close = next((i for i in range(brace_at + 1, len(clause)) if clause[i]["value"] == "}"), len(clause))
                for specifier in _split_top_level(clause[brace_at + 1:close]):
                    specifier_names = [item["value"] for item in specifier if item["kind"] == "identifier" and item["value"] != "as"]
                    if not specifier_names:
                        continue
                    original, alias = specifier_names[0], specifier_names[-1]
                    if original in {"Flagsmith", "FlagsmithClient", "FlagsmithEnvironment", "createFlagsmithClient"}:
                        constructors.add(alias)
                    elif original == "useFlags":
                        hooks.add(alias)
                    elif original in {"hasFeature", "isFeatureEnabled", "isEnabled", "getFeatureValue", "getValue"}:
                        direct_functions.add(alias)

        # Resolve ordinary client aliases and clients instantiated from imported SDK constructors.
        for index in range(len(tokens) - 3):
            if tokens[index]["value"] not in {"const", "let", "var"} or tokens[index + 1]["kind"] != "identifier":
                continue
            name = tokens[index + 1]["value"]
            cursor = index + 2
            while cursor < len(tokens) and tokens[cursor]["value"] not in {"=", ";", "{"}:
                cursor += 1
            if cursor >= len(tokens) or tokens[cursor]["value"] != "=":
                continue
            rhs = cursor + 1
            if rhs < len(tokens) and tokens[rhs]["value"] == "new":
                rhs += 1
            if rhs < len(tokens) and (tokens[rhs]["value"] in receivers or tokens[rhs]["value"] in constructors):
                receivers.add(name)

        def current_scope(open_index: int, previous: str) -> str:
            boundary = 0
            for j in range(open_index - 1, -1, -1):
                if tokens[j]["value"] in {";", "{", "}"}:
                    boundary = j + 1
                    break
            prefix = tokens[boundary:open_index]
            for j, item in enumerate(prefix):
                if item["value"] in {"function", "class"} and j + 1 < len(prefix):
                    if prefix[j + 1]["kind"] == "identifier":
                        return prefix[j + 1]["value"]
            for j, item in enumerate(prefix):
                if item["value"] == "=>":
                    for k in range(j - 1, 0, -1):
                        if prefix[k]["value"] == "=" and prefix[k - 1]["kind"] == "identifier":
                            return prefix[k - 1]["value"]
            if prefix and prefix[-1]["value"] == ")":
                depth = 0
                for j in range(len(prefix) - 1, -1, -1):
                    if prefix[j]["value"] == ")":
                        depth += 1
                    elif prefix[j]["value"] == "(":
                        depth -= 1
                        if depth == 0 and j > 0:
                            candidate = prefix[j - 1]["value"]
                            if candidate not in {"if", "for", "while", "switch", "catch", "with"}:
                                return candidate
            return previous

        def emit(key: Optional[str], line_number: int, confidence: float, scope: str) -> None:
            snippet = lines[line_number - 1].strip() if 0 < line_number <= len(lines) else ""
            findings.append({
                "flag_key": key or "[dynamic_reference]",
                "file_path": file_path,
                "line_number": line_number,
                "symbol_name": scope,
                "parser_confidence": confidence,
                "evidence_snippet": snippet,
            })

        def scan_call(open_index: int, call_line: int, scope: str, is_hook: bool) -> None:
            close = _matching_token(tokens, open_index, "(", ")")
            args = _split_top_level(tokens[open_index + 1:close if close is not None else len(tokens)])
            first = args[0] if args else []
            if not first:
                return
            if is_hook and first[0]["value"] == "[" and first[-1]["value"] == "]":
                dynamic = False
                for element in _split_top_level(first[1:-1]):
                    if not element:
                        continue
                    if len(element) == 1 and element[0]["kind"] == "string":
                        emit(element[0]["value"], element[0]["line"], 0.95, scope)
                    elif len(element) == 1 and element[0]["kind"] == "template" and "${" not in element[0]["value"]:
                        emit(element[0]["value"], element[0]["line"], 0.95, scope)
                    else:
                        dynamic = True
                if dynamic:
                    emit(None, call_line, 0.45, scope)
                return
            if len(first) == 1 and first[0]["kind"] == "string":
                emit(first[0]["value"], first[0]["line"], 0.95, scope)
            elif len(first) == 1 and first[0]["kind"] == "template" and "${" not in first[0]["value"]:
                emit(first[0]["value"], first[0]["line"], 0.95, scope)
            else:
                emit(None, call_line, 0.45, scope)

        scopes = ["module_scope"]
        for index, token in enumerate(tokens):
            value = token["value"]
            if value == "{":
                scopes.append(current_scope(index, scopes[-1]))
                continue
            if value == "}":
                if len(scopes) > 1:
                    scopes.pop()
                continue
            method = None
            opening = None
            is_hook = False
            if token["kind"] == "identifier" and index + 1 < len(tokens) and tokens[index + 1]["value"] == "(":
                if value in hooks:
                    method, opening, is_hook = value, index + 1, True
                elif value in direct_functions and (index == 0 or tokens[index - 1]["value"] not in {".", "?."}):
                    method, opening = value, index + 1
            if token["kind"] == "identifier" and index + 3 < len(tokens):
                if (
                    value in receivers
                    and tokens[index + 1]["value"] in {".", "?."}
                    and tokens[index + 2]["kind"] == "identifier"
                    and tokens[index + 2]["value"] in {"hasFeature", "isFeatureEnabled", "isEnabled", "getFeatureValue", "getValue"}
                    and tokens[index + 3]["value"] == "("
                ):
                    method, opening = tokens[index + 2]["value"], index + 3
            if opening is not None:
                scan_call(opening, token["line"], scopes[-1], is_hook)
        return findings

    async def load_repository_sources(
        self, repository_url: str, ref: str, github_token: Optional[str] = None
    ) -> tuple[Dict[str, str], Optional[str]]:
        """Fetch and parse a bounded GitHub archive without blocking the event loop."""
        if github_token is None:
            archive = await asyncio.to_thread(self.fetch_public_github_zip, repository_url, ref)
        else:
            archive = await asyncio.to_thread(self.fetch_public_github_zip, repository_url, ref, github_token)
        files, archive_sha = await asyncio.gather(
            asyncio.to_thread(self.extract_source_files_from_zip, archive),
            asyncio.to_thread(self.extract_archive_commit_sha, archive),
        )
        return files, archive_sha

    def scan_source_files(self, files_to_scan: Dict[str, str]) -> List[Dict[str, Any]]:
        """Run CPU-bound language parsing outside the async event loop."""
        findings: List[Dict[str, Any]] = []
        for file_path, source in files_to_scan.items():
            if file_path.endswith(".py"):
                findings.extend(self.scan_python_content(source, file_path))
            else:
                findings.extend(self.scan_regex_content(source, file_path))
        return findings

    async def execute_scan(
        self,
        repository_id: uuid.UUID,
        commit_sha: str = "HEAD",
        branch: str = "main",
        custom_files: Optional[Dict[str, str]] = None,
        background_job_id: Optional[uuid.UUID] = None,
        github_token: Optional[str] = None,
    ) -> Scan:
        """Executes a code scan across supplied or live repository source files and records references."""
        if background_job_id is not None:
            prior = (await self.db.execute(select(Scan).where(
                Scan.organization_id == self.organization_id,
                Scan.background_job_id == background_job_id,
            ))).scalar_one_or_none()
            if prior is not None:
                return prior

        # Verify repository exists and belongs to this organization
        stmt_repo = select(Repository).where(
            Repository.id == repository_id,
            Repository.organization_id == self.organization_id,
        )
        repo = (await self.db.execute(stmt_repo)).scalar_one_or_none()
        if not repo:
            raise ValueError(f"Repository {repository_id} not found in this organization.")

        target_branch = branch or repo.default_branch or "main"
        scan = Scan(
            organization_id=self.organization_id,
            repository_id=repository_id,
            commit_sha=commit_sha,
            branch=target_branch,
            background_job_id=background_job_id,
            status=ScanStatus.RUNNING,
        )
        self.db.add(scan)
        await self.db.commit()
        await self.db.refresh(scan)

        try:
            # Query existing registered Flagsmith flags for this organization to match against
            stmt_flags = select(FeatureFlag.key).join(FeatureFlag.project).where(
                FeatureFlag.project.has(organization_id=self.organization_id)
            )
            known_flags = set((await self.db.execute(stmt_flags)).scalars().all())

            # Determine files to scan
            if custom_files:
                files_to_scan = custom_files
            else:
                target_ref = commit_sha if commit_sha and commit_sha != "HEAD" else target_branch
                files_to_scan, archive_sha = await self.load_repository_sources(
                    repo.repo_url, target_ref, github_token=github_token
                )
                if archive_sha:
                    scan.commit_sha = archive_sha
                if not files_to_scan:
                    raise ValueError(f"No scannable source code files (.py, .ts, .tsx, .js) found in repository {repo.name}.")

            all_findings = await asyncio.to_thread(self.scan_source_files, files_to_scan)

            # Persist findings into flag_references
            for f in all_findings:
                flag_key = f["flag_key"]
                is_known = flag_key in known_flags
                ref_status = ReferenceStatus.CONFIRMED if is_known else ReferenceStatus.UNRESOLVED

                ref = FlagReference(
                    organization_id=self.organization_id,
                    scan_id=scan.id,
                    repository_id=repository_id,
                    flag_key=flag_key,
                    file_path=f["file_path"],
                    line_number=f["line_number"],
                    symbol_name=f.get("symbol_name"),
                    parser_confidence=f.get("parser_confidence", 1.0),
                    evidence_snippet=f.get("evidence_snippet"),
                    status=ref_status,
                )
                self.db.add(ref)

            scan.files_scanned = len(files_to_scan)
            scan.findings_count = len(all_findings)
            scan.status = ScanStatus.COMPLETED
            await self.db.commit()
            await self.db.refresh(scan)
            try:
                from app.services.dependency_engine import DependencyEngine

                await DependencyEngine(self.db, self.organization_id).build_inferred_graph_from_references()
            except Exception:
                logger.exception("Scan completed but dependency graph rebuild failed", extra={"scan_id": str(scan.id)})
            return scan

        except Exception as e:
            scan_id = scan.id
            await self.db.rollback()
            logger.error(f"Scan failed for repo {repository_id}: {e}", exc_info=True)
            failed_scan = (await self.db.execute(select(Scan).where(
                Scan.id == scan_id,
                Scan.organization_id == self.organization_id,
            ))).scalar_one_or_none()
            if failed_scan is None:
                raise
            failed_scan.status = ScanStatus.FAILED
            failed_scan.error_message = str(e)[:2000]
            await self.db.commit()
            await self.db.refresh(failed_scan)
            return failed_scan
