"""Generate source-checked API tables and use-case specifications; no business requests."""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import re
import textwrap
import urllib.request
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

from docx import Document
from docx.enum.section import WD_ORIENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/specifications"
HTTP = {"get", "post", "put", "patch", "delete", "head", "options"}


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, data) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def dependencies(node) -> set[str]:
    names = set()
    for item in ast.walk(node):
        if isinstance(item, ast.Call) and isinstance(item.func, ast.Name) and item.func.id in {"Depends", "Security"}:
            if item.args:
                names.add(ast.unparse(item.args[0]))
    return names


def router_mounts() -> list[tuple[Path, str]]:
    """Follow the literal include_router graph rather than globbing retired files."""
    mounts = []
    main = ast.parse((ROOT / "server/app/main.py").read_text(encoding="utf-8-sig"))
    package = ROOT / "server/app/api/v1/__init__.py"
    tree = ast.parse(package.read_text(encoding="utf-8-sig"))
    aliases = {alias.asname or alias.name: statement.module
               for statement in tree.body if isinstance(statement, ast.ImportFrom)
               for alias in statement.names if alias.name == "router"}
    for node in main.body:
        if not isinstance(node, ast.Expr) or not isinstance(node.value, ast.Call):
            continue
        call = node.value
        if not isinstance(call.func, ast.Attribute) or ast.unparse(call.func) != "app.include_router":
            continue
        name = ast.unparse(call.args[0])
        prefix = next((ast.literal_eval(k.value) for k in call.keywords if k.arg == "prefix"), "")
        if name == "api_router":
            for inner in tree.body:
                if isinstance(inner, ast.Expr) and isinstance(inner.value, ast.Call):
                    inclusion = inner.value
                    if isinstance(inclusion.func, ast.Attribute) and ast.unparse(inclusion.func) == "api_router.include_router":
                        module = aliases[ast.unparse(inclusion.args[0])]
                        inner_prefix = next((ast.literal_eval(k.value) for k in inclusion.keywords if k.arg == "prefix"), "")
                        mounts.append((package.parent / f"{module}.py", prefix + inner_prefix))
        elif name in {"oauth.router", "rag.router"}:
            mounts.append((package.parent / f"{name.split('.')[0]}.py", prefix))
        else:
            raise ValueError(f"Unresolved router mount: {name}")
    mounts.append((ROOT / "server/app/main.py", ""))
    return mounts


def source_routes() -> list[dict]:
    result = []
    shared = ast.parse((ROOT / "server/app/api/deps.py").read_text(encoding="utf-8-sig"))
    shared_functions = {n.name: n for n in shared.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
    for path, mount in router_mounts():
        text = path.read_text(encoding="utf-8-sig")
        tree = ast.parse(text)
        functions = {**shared_functions, **{n.name: n for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}}
        prefix, router_dependencies = "", set()
        for node in tree.body:
            if isinstance(node, ast.Assign) and isinstance(node.value, ast.Call) and ast.unparse(node.value.func) == "APIRouter":
                prefix = next((ast.literal_eval(k.value) for k in node.value.keywords if k.arg == "prefix"), "")
                router_dependencies = dependencies(node.value)
        for node in tree.body:
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            for decorator in node.decorator_list:
                if not isinstance(decorator, ast.Call) or not isinstance(decorator.func, ast.Attribute):
                    continue
                if decorator.func.attr not in HTTP or ast.unparse(decorator.func.value) not in {"router", "app"}:
                    continue
                route = mount + (prefix if ast.unparse(decorator.func.value) == "router" else "") + ast.literal_eval(decorator.args[0])
                deps = dependencies(node) | router_dependencies
                expanded = set(deps)
                pending = list(deps)
                while pending:
                    dependency = pending.pop()
                    if dependency in functions and dependency != "get_current_user_optional":
                        for child in dependencies(functions[dependency]):
                            if child not in expanded:
                                expanded.add(child)
                                pending.append(child)
                auth = "Không thấy Depends xác thực tại router/handler; xem lưu ý phạm vi."
                if any("admin" in name.lower() for name in expanded):
                    auth = "JWT + ADMIN (dependency); kiểm quyền nghiệp vụ tại service."
                elif "get_current_user" in expanded:
                    auth = "JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token."
                elif "get_current_user_optional" in expanded:
                    auth = "JWT tùy chọn tại dependency; xem flow sử dụng."
                codes = set()
                for child in ast.walk(node):
                    if isinstance(child, ast.Call) and ast.unparse(child.func).endswith("HTTPException"):
                        code = next((k.value for k in child.keywords if k.arg == "status_code"), child.args[0] if child.args else None)
                        if isinstance(code, ast.Constant) and isinstance(code.value, int):
                            codes.add(code.value)
                        elif code is not None:
                            match = re.search(r"HTTP_(\d{3})_", ast.unparse(code))
                            if match:
                                codes.add(int(match.group(1)))
                body = ast.get_source_segment(text, node) or ""
                result.append({"key": decorator.func.attr.upper() + " " + route,
                               "method": decorator.func.attr.upper(), "path": route, "module": path.stem,
                               "handler": node.name, "source": path.relative_to(ROOT).as_posix(), "line": node.lineno,
                               "description_source": ast.get_docstring(node) or "",
                               "auth": auth, "dependencies": sorted(expanded), "handler_http_errors": sorted(codes),
                               "sse": "text/event-stream" in body,
                               "compatibility": path.stem in {"oauth", "rag"}})
    keys = [r["key"] for r in result]
    if len(keys) != len(set(keys)):
        raise ValueError("Duplicate method/URL in source route graph")
    return sorted(result, key=lambda r: (r["module"], r["path"], r["method"]))


def capture(url: str) -> dict:
    OUT.mkdir(parents=True, exist_ok=True)
    # OpenAPI describes request/response types; this never calls a mutating API.
    with urllib.request.urlopen(url, timeout=30) as response:
        snapshot = json.load(response)
    expected = {f"{m.upper()} {p}" for p, data in snapshot["paths"].items() for m in data if m in HTTP}
    routes = source_routes()
    actual = {r["key"] for r in routes}
    if actual != expected:
        raise ValueError(f"OpenAPI/source drift; source-only={sorted(actual-expected)}; OpenAPI-only={sorted(expected-actual)}")
    write_json(OUT / "openapi_snapshot.json", snapshot)
    return snapshot


def schema_label(schema: dict) -> str:
    if "$ref" in schema:
        return schema["$ref"].rsplit("/", 1)[-1]
    if "anyOf" in schema or "oneOf" in schema:
        return " / ".join(schema_label(s) for s in schema.get("anyOf", schema.get("oneOf", [])))
    if "allOf" in schema:
        return " & ".join(schema_label(s) for s in schema["allOf"])
    kind = schema.get("type", "object")
    if kind == "array":
        kind = "array<" + schema_label(schema.get("items", {})) + ">"
    if schema.get("format"):
        kind += " (" + schema["format"] + ")"
    constraints = {k: schema[k] for k in ("enum", "const", "minimum", "maximum", "minLength", "maxLength", "minItems", "maxItems", "pattern", "default") if k in schema}
    return kind + ("; " + json.dumps(constraints, ensure_ascii=False) if constraints else "")


def resolve(schema: dict, snapshot: dict) -> dict:
    if "$ref" in schema:
        return snapshot["components"]["schemas"][schema["$ref"].rsplit("/", 1)[-1]]
    return schema


def md_cell(value) -> str:
    return str(value).replace("|", "\\|").replace("\n", "<br>")


def overview_description(row: dict, titles: dict) -> str:
    title = titles.get(row["module"], {}).get(row["handler"])
    if not title:
        raise ValueError(f"Missing Vietnamese API description: {row['module']}.{row['handler']}")
    return title


def operations(snapshot: dict) -> list[dict]:
    routes = source_routes()
    keys = {f"{m.upper()} {p}" for p, data in snapshot["paths"].items() for m in data if m in HTTP}
    if {r["key"] for r in routes} != keys:
        raise ValueError("Saved OpenAPI no longer matches registered source routes; recapture")
    titles = read_json(OUT / "api_titles_vi.json")
    for index, row in enumerate(routes, 1):
        row.update(id=f"API-{index:03d}", description_vi=overview_description(row, titles))
        row["openapi"] = snapshot["paths"][row["path"]][row["method"].lower()]
    return routes


def usecase_operations(usecases: list[dict], rows: list[dict]) -> dict[str, list[dict]]:
    """Every method/URL must map to a reviewed use case, not a generated catch-all."""
    required = {"id", "group", "name", "actor", "preconditions", "trigger", "main_flow", "alternatives", "postconditions", "rules", "operations"}
    ids = [uc.get("id") for uc in usecases]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate use case ID")
    for uc in usecases:
        if not required <= set(uc) or any(not uc[key] for key in required):
            raise ValueError(f"Incomplete use case fields: {uc.get('id')}")
        if len(uc["main_flow"]) < 3:
            raise ValueError("A use case needs a concrete multi-step main flow")
        for selector in uc["operations"]:
            candidates = [r for r in rows if r["module"] == selector[0]]
            if len(selector) < 2 or not candidates or any(
                handler != "*" and handler not in {r["handler"] for r in candidates}
                for handler in selector[1:]
            ):
                raise ValueError(f"Unknown API selector in {uc['id']}: {selector}")
    assignment = {}
    for uc in usecases:
        selected = []
        for row in rows:
            if any(row["module"] == selector[0] and (selector[1] == "*" or row["handler"] in selector[1:])
                   for selector in uc["operations"]):
                selected.append(row)
        if not selected:
            raise ValueError(f"Use case has no source operation: {uc['id']}")
        assignment[uc["id"]] = selected
    covered = {r["key"] for selected in assignment.values() for r in selected}
    missing = {r["key"] for r in rows} - covered
    if missing:
        raise ValueError(f"APIs missing from use cases: {sorted(missing)}")
    return assignment


def document(landscape: bool = False):
    doc = Document()
    sec = doc.sections[0]
    sec.orientation = WD_ORIENT.LANDSCAPE if landscape else WD_ORIENT.PORTRAIT
    sec.page_width, sec.page_height = (Cm(29.7), Cm(21)) if landscape else (Cm(21), Cm(29.7))
    sec.top_margin = sec.bottom_margin = Cm(1.6)
    sec.left_margin = sec.right_margin = Cm(1.8)
    for style in ["Normal", "Title", "Heading 1", "Heading 2", "Heading 3"]:
        doc.styles[style].font.name = "Arial"
    doc.styles["Normal"].font.size = Pt(10)
    doc.styles["Normal"].paragraph_format.space_after = Pt(4)
    header = sec.header.paragraphs[0]
    header.text = "TheDocAI | Đặc tả theo source | 26/10/2026"
    footer = sec.footer.paragraphs[0]
    footer.text = "Tài liệu không thay thế kết quả kiểm thử / nghiệm thu. | Trang "
    field = OxmlElement("w:fldSimple")
    field.set(qn("w:instr"), "PAGE")
    footer._p.append(field)
    return doc


def table(doc, headers: list[str], data: list[list[str]], widths: list[float] | None = None):
    result = doc.add_table(rows=1, cols=len(headers))
    result.style = "Table Grid"
    result.autofit = widths is None
    if widths:
        for col, width in zip(result.columns, widths, strict=True):
            col.width = Cm(width)
    for index, (cell, text) in enumerate(zip(result.rows[0].cells, headers, strict=True)):
        if widths:
            cell.width = Cm(widths[index])
        cell.text = text
        for run in cell.paragraphs[0].runs:
            run.bold = True
    repeat = OxmlElement("w:tblHeader")
    result.rows[0]._tr.get_or_add_trPr().append(repeat)
    for row in data:
        for index, (cell, text) in enumerate(zip(result.add_row().cells, row, strict=True)):
            if widths:
                cell.width = Cm(widths[index])
            cell.text = str(text)
            for paragraph in cell.paragraphs:
                paragraph.paragraph_format.space_after = Pt(2)
                for run in paragraph.runs:
                    run.font.size = Pt(9)
    doc.add_paragraph()
    return result


def diagram_source(group: str, usecases: list[dict]) -> str:
    lines = ["@startuml", "!theme plain", "left to right direction",
             "skinparam defaultFontName Arial", "skinparam defaultFontSize 18",
             "skinparam shadowing false", "skinparam nodesep 22", "skinparam ranksep 35",
             f"title TheDocAI - {group}"]
    actors = {}
    for uc in usecases:
        actor = ("Quản trị viên" if uc["actor"].startswith("ADMIN") else
                 "Khách / người dùng" if group in {"Danh tính", "Tương thích legacy"} else
                 "Chủ workspace" if uc["actor"] == "OWNER" else "Người dùng có quyền")
        if actor not in actors:
            alias = f"A{len(actors) + 1}"
            actors[actor] = alias
            lines.append(f'actor "{actor}" as {alias}')
    lines.append('rectangle "TheDocAI - phạm vi chức năng" {')
    for uc in usecases:
        label = uc["id"] + "\\n" + "\\n".join(textwrap.wrap(uc["name"], 42))
        lines.append(f'  usecase "{label}" as {uc["id"].replace("-", "_")}')
    lines.append("}")
    for uc in usecases:
        actor = ("Quản trị viên" if uc["actor"].startswith("ADMIN") else
                 "Khách / người dùng" if group in {"Danh tính", "Tương thích legacy"} else
                 "Chủ workspace" if uc["actor"] == "OWNER" else "Người dùng có quyền")
        lines.append(f'{actors[actor]} -- {uc["id"].replace("-", "_")}')
    lines += ["legend bottom", "Vai trò và điều kiện chính xác: xem đặc tả từng UC.",
              "Không suy quan hệ include/extend từ việc dùng chung API.",
              "Nhóm legacy là kiểm kê giới hạn, không phải chức năng đã nghiệm thu.",
              "endlegend", "@enduml"]
    return "\n".join(lines) + "\n"


def write_diagrams(usecases: list[dict]) -> list[dict]:
    import fitz
    from render_report_diagrams import find_tools, render_svg, vector_pdf

    java, jar = find_tools(SimpleNamespace(java=None, jar=None))
    folder = OUT / "diagrams"
    folder.mkdir(parents=True, exist_ok=True)
    result = []
    for index, group in enumerate(dict.fromkeys(u["group"] for u in usecases), 1):
        name = f"usecase_{index:02d}"
        source = folder / (name + ".puml")
        content = diagram_source(group, [u for u in usecases if u["group"] == group])
        svg = folder / (name + ".svg")
        png = folder / (name + ".png")
        pdf = folder / (name + ".pdf")
        changed = not source.exists() or source.read_text(encoding="utf-8") != content
        source.write_text(content, encoding="utf-8")
        if changed or not all(p.exists() for p in [svg, png, pdf]):
            render_svg(source, svg, java, jar)
            vector = vector_pdf(svg)
            try:
                vector.save(pdf)
                scale = min(2.5, 3000 / max(vector[0].rect.width, vector[0].rect.height))
                vector[0].get_pixmap(matrix=fitz.Matrix(scale, scale), alpha=False).save(png)
            finally:
                vector.close()
        result.append({"group": group, "name": name, "use_cases": [u["id"] for u in usecases if u["group"] == group]})
    write_json(folder / "index.json", result)
    (folder / "README.md").write_text("# Sơ đồ Use Case tiếng Việt\n\n"
        + f"Mỗi miền có một hình; đặc tả chi tiết giữ nguyên {len(usecases)} UC trong tài liệu Word/Markdown.\n\n"
        + "| Miền | PNG chèn báo cáo | Vector SVG | PDF | Nguồn |\n|---|---|---|---|---|\n"
        + "\n".join(f"| {r['group']} | [PNG]({r['name']}.png) | [SVG]({r['name']}.svg) | [PDF]({r['name']}.pdf) | [PUML]({r['name']}.puml) |" for r in result) + "\n", encoding="utf-8")
    return result


API_SCOPE = [
    "Bảng gồm mọi thao tác được đăng ký trong source và khớp OpenAPI snapshot; không suy endpoint đã được test chỉ vì có trong tài liệu.",
    "URL trong bảng là đường dẫn tương đối. Base URL mẫu: http://localhost:8000; thay host triển khai thực tế. Không ghép /api/v1 hai lần.",
    "Query, header, body và schema dưới đây lấy từ OpenAPI; quyền và HTTPException được bổ sung từ AST source. Lỗi sâu trong service/provider có thể nhiều hơn danh sách này.",
    "Auth mô tả dependency router/handler; không tự chứng nhận ACL service. Public OAuth callback dùng state/nonce riêng; không phải mọi endpoint thiếu JWT đều là lỗ hổng.",
    "Riêng /api/v1/oauth/* legacy không có dependency JWT, dùng state cố định ở source; không coi là flow liên kết CloudCode an toàn. Dùng /api/v1/cloudcode/oauth/* cho sản phẩm.",
    "Compatibility /api/rag/ingest là placeholder, /api/rag/query hiện gọi AI với contexts rỗng, không phải RAG có ACL như /api/v1/chat/stream. Các route này có trong API nhưng không được mô tả như tính năng đã hoàn thiện.",
    "SSE, redirect, HTML và file download có thể không được OpenAPI khai báo đầy đủ content-type/model. Các mục tương ứng ghi rõ giới hạn, không tự gán JSON thành phản hồi thực tế.",
    "Không đưa token, API key, tài khoản người dùng hoặc dữ liệu DB vào ví dụ. Mã lỗi OpenAPI khác lỗi trích handler; cả hai không phải danh sách đầy đủ mọi lỗi runtime.",
]


def write_api(rows: list[dict], snapshot: dict) -> None:
    doc = document(True)
    doc.add_heading("BẢNG ĐẶC TẢ API THEDOCAI", 0)
    doc.add_paragraph(f"{len(rows)} thao tác HTTP / {len(snapshot['paths'])} URL. Ngày đối chiếu: 26/10/2026.")
    md = ["# Bảng đặc tả API TheDocAI", "", f"{len(rows)} thao tác HTTP / {len(snapshot['paths'])} URL; đối chiếu 26/10/2026.", ""]
    for text in API_SCOPE:
        doc.add_paragraph(text, style="List Bullet")
        md.append("- " + text)
    groups = sorted({r["module"] for r in rows})
    for group in groups:
        items = [r for r in rows if r["module"] == group]
        doc.add_heading(f"{group} - {len(items)} thao tác", 1)
        headers = ["Mã API", "Method", "URL", "Mô tả", "Xác thực / quyền"]
        data = [[r["id"], r["method"], r["path"], r["description_vi"], r["auth"]] for r in items]
        table(doc, headers, data, [1.6, 1.6, 8, 9, 5.8])
        md += ["", f"## {group}", "", "| " + " | ".join(headers) + " |", "|---|---|---|---|---|"]
        md += ["| " + " | ".join(md_cell(c) for c in row) + " |" for row in data]
    doc.add_heading("Chi tiết request / response từng endpoint", 1)
    for row in rows:
        op = row["openapi"]
        doc.add_heading(row["id"] + " - " + row["description_vi"], 2)
        details = [["Method / URL", row["key"]], ["Mô tả", row["description_vi"]], ["Xác thực", row["auth"]],
                   ["Source", f"{row['source']}:{row['line']}::{row['handler']}"],
                   ["Dependency", ", ".join(row["dependencies"]) or "Không khai báo"],
                   ["Lỗi trích từ handler", ", ".join(map(str, row["handler_http_errors"])) or "Không có literal HTTPException; không đồng nghĩa không lỗi"],
                   ["Handler ghi chú gốc", row["description_source"] or "Không có docstring"]]
        if row["sse"]:
            details.append(["Streaming", "text/event-stream theo source. Xem hợp đồng Chat trong API_REFERENCE.md; OpenAPI JSON response chưa mô tả đủ SSE."])
        if row["compatibility"]:
            details.append(["Giới hạn", "Legacy/compatibility: không dùng làm flow chính; xem cảnh báo đầu tài liệu và UC tương ứng."])
        table(doc, ["Thuộc tính", "Giá trị"], details, [4, 22])
        fields = [[p["in"], p["name"], str(p.get("required", False)), schema_label(p.get("schema", {})), p.get("description", "")]
                  for p in op.get("parameters", [])]
        request = op.get("requestBody", {})
        for content_type, media in request.get("content", {}).items():
            schema = media.get("schema", {})
            fields.append(["body / " + content_type, "(toàn body)", str(request.get("required", False)), schema_label(schema), request.get("description", "")])
            resolved = resolve(schema, snapshot)
            for key, value in resolved.get("properties", {}).items():
                fields.append(["body", key, str(key in resolved.get("required", [])), schema_label(value), value.get("description", "")])
        table(doc, ["Vị trí / media", "Tên", "Bắt buộc", "Kiểu / giới hạn", "Mô tả schema"],
              fields or [["-", "-", "-", "Không khai báo request parameters/body", "-"]], [4, 4, 2, 10, 6])
        responses = []
        for code, response in op.get("responses", {}).items():
            content = response.get("content", {})
            responses.append([code, response.get("description", ""), "\n".join(f"{kind}: {schema_label(media.get('schema', {}))}" for kind, media in content.items()) or "Không khai báo body/schema"])
        table(doc, ["HTTP OpenAPI", "Mô tả", "Content-type / schema"], responses, [3, 8, 15])
    doc.add_heading("Phụ lục schema dùng chung", 1)
    for name, schema in sorted(snapshot.get("components", {}).get("schemas", {}).items()):
        doc.add_heading(name, 2)
        doc.add_paragraph(schema.get("description", "Schema do OpenAPI khai báo."))
        fields = [[k, str(k in schema.get("required", [])), schema_label(v), v.get("description", "")]
                  for k, v in schema.get("properties", {}).items()]
        table(doc, ["Trường", "Bắt buộc", "Kiểu / constraint", "Mô tả"], fields or [["(toàn schema)", "-", schema_label(schema), "-"]], [5, 2, 11, 8])
    doc.save(OUT / "API_TABLES_FULL_VI.docx")
    (OUT / "API_TABLES_FULL_VI.md").write_text("\n".join(md) + "\n", encoding="utf-8")


def write_usecases(usecases: list[dict], assignment: dict) -> None:
    from PIL import Image

    doc = document()
    doc.add_heading("ĐẶC TẢ USE CASE THEDOCAI", 0)
    scope = "Đối chiếu source 26/10/2026. Mô tả hành vi triển khai và giới hạn, không phải biên bản test PASS. ERD mục tiêu telemetry chưa triển khai không nằm trong chức năng hiện hành."
    doc.add_paragraph(scope)
    md = ["# Đặc tả Use Case TheDocAI", "", scope, "", "## Tác nhân", "",
          "- Khách: đăng ký, đăng nhập, OTP/OAuth theo điều kiện từng flow.",
          "- Người dùng đã xác thực: phạm vi workspace còn membership; dữ liệu cá nhân còn kiểm owner.",
          "- OWNER / EDITOR / VIEWER: quyền workspace theo service, không đồng nhất với global ADMIN.",
          "- ADMIN: quản trị người dùng / workspace, monitoring; không mặc định bỏ mọi personal ACL.",
          "- Tác nhân ngoài: Google OAuth, SMTP, provider AI, TTS; worker / scheduler là thành phần hệ thống, không phải người dùng.", ""]
    for text in md[4:]:
        if text.startswith("- "):
            doc.add_paragraph(text[2:], style="List Bullet")
    doc.add_heading("Danh mục Use Case", 1)
    table(doc, ["Mã", "Tên", "Tác nhân"], [[u["id"], u["name"], u["actor"]] for u in usecases], [2, 9, 6])
    doc.add_heading("Sơ đồ theo miền nghiệp vụ", 1)
    diagrams = read_json(OUT / "diagrams/index.json")
    md += ["## Sơ đồ theo miền", "", "[13 sơ đồ PNG/SVG/PDF và nguồn PlantUML](diagrams/README.md)", ""]
    for diagram in diagrams:
        doc.add_page_break()
        doc.add_heading(diagram["group"], 2)
        path = OUT / "diagrams" / (diagram["name"] + ".png")
        with Image.open(path) as bitmap:
            width = min(16.5, 21 * bitmap.width / bitmap.height)
        doc.add_picture(str(path), width=Cm(width))
        doc.add_paragraph("Các UC: " + ", ".join(diagram["use_cases"]) + ". Quyền cụ thể xem bảng đặc tả.")
    for uc in usecases:
        doc.add_page_break()
        doc.add_heading(uc["id"] + " - " + uc["name"], 1)
        endpoints = assignment[uc["id"]]
        values = [["Mục tiêu", uc["name"]], ["Tác nhân", uc["actor"]], ["Phạm vi", uc.get("scope", "Tính năng hiện hành; giới hạn riêng ghi tại luồng thay thế.")],
                  ["Tiền điều kiện", "\n".join(uc["preconditions"])], ["Kích hoạt", uc["trigger"]],
                  ["Luồng chính", "\n".join(f"{i}. {v}" for i, v in enumerate(uc["main_flow"], 1))],
                  ["Luồng thay thế / ngoại lệ", "\n".join(uc["alternatives"])],
                  ["Hậu điều kiện", "\n".join(uc["postconditions"])],
                  ["Quy tắc nghiệp vụ / giới hạn", "\n".join(uc["rules"])]]
        table(doc, ["Mục đặc tả", "Nội dung"], values, [4, 13.4])
        if uc.get("variants"):
            doc.add_heading("Biến thể theo loại sản phẩm học tập", 2)
            headers = ["Loại", "Đầu vào", "Xử lý riêng", "Đầu ra", "Điều kiện / giới hạn"]
            data = [[v["id"] + "\n" + v["name"], v["inputs"], v["behavior"], v["output"], v["limits"]] for v in uc["variants"]]
            table(doc, headers, data, [2.7, 3, 4.5, 3, 4.2])
        table(doc, ["API", "Method / URL", "Source"],
              [[r["id"], r["key"], f"{r['source']}:{r['line']}"] for r in endpoints], [2, 9, 6.4])
        md += [f"## {uc['id']} - {uc['name']}", "", "| Mục | Nội dung |", "|---|---|"]
        md += ["| " + md_cell(key) + " | " + md_cell(value) + " |" for key, value in values]
        if uc.get("variants"):
            md += ["", "### Biến thể sản phẩm học tập", "", "| " + " | ".join(headers) + " |", "|---|---|---|---|---|"]
            md += ["| " + " | ".join(md_cell(c) for c in row) + " |" for row in data]
        md += ["", "### API liên quan", ""]
        md += [f"- `{r['key']}` ({r['id']}): [{r['handler']}](../../{r['source']}) (dòng {r['line']})" for r in endpoints]
        md += [""]
    doc.save(OUT / "USE_CASE_SPECIFICATIONS_VI.docx")
    (OUT / "USE_CASE_SPECIFICATIONS_VI.md").write_text("\n".join(md) + "\n", encoding="utf-8")


def source_hashes() -> dict:
    paths = {p for p, _ in router_mounts()} | {ROOT / "server/app/api/v1/__init__.py", ROOT / "server/app/api/deps.py"}
    paths |= set((ROOT / "server/app/schemas").glob("*.py"))
    paths |= {ROOT / "server/app/models/schemas.py", OUT / "api_titles_vi.json", OUT / "use_cases_vi.json"}
    paths |= {Path(__file__).resolve(), ROOT / "scripts/render_report_diagrams.py"}
    paths |= set((ROOT / "server/app/services").rglob("*.py"))
    paths |= set((ROOT / "server/app/queue").rglob("*.py"))
    paths |= {p for p in (ROOT / "frontend/src").rglob("*") if p.suffix in {".ts", ".tsx"}}
    return {p.relative_to(ROOT).as_posix(): digest(p) for p in sorted(paths)}


def output_hashes() -> dict:
    paths = [OUT / name for name in ["API_TABLES_FULL_VI.docx", "API_TABLES_FULL_VI.md",
             "USE_CASE_SPECIFICATIONS_VI.docx", "USE_CASE_SPECIFICATIONS_VI.md", "api_inventory.json"]]
    paths += list((OUT / "diagrams").glob("*"))
    return {p.relative_to(OUT).as_posix(): digest(p) for p in sorted(paths) if p.is_file()}


def build() -> dict:
    before = source_hashes()
    snapshot = read_json(OUT / "openapi_snapshot.json")
    rows = operations(snapshot)
    usecases = read_json(OUT / "use_cases_vi.json")
    assignment = usecase_operations(usecases, rows)
    write_diagrams(usecases)
    write_api(rows, snapshot)
    write_usecases(usecases, assignment)
    write_json(OUT / "api_inventory.json", rows)
    if source_hashes() != before:
        raise ValueError("Source changed during documentation generation")
    receipt = {"generated_at_utc": datetime.now(timezone.utc).isoformat(), "operations": len(rows),
               "urls": len(snapshot["paths"]), "schemas": len(snapshot.get("components", {}).get("schemas", {})),
               "use_cases": len(usecases), "groups": dict(Counter(r["module"] for r in rows)),
               "source_hashes": before, "openapi_sha256": digest(OUT / "openapi_snapshot.json"),
               "output_hashes": output_hashes(),
               "scope": "Source/OpenAPI/specification generation only; no business endpoint tests or product acceptance."}
    write_json(OUT / "specification_manifest.json", receipt)
    return receipt


def verify() -> dict:
    receipt = read_json(OUT / "specification_manifest.json")
    if receipt["source_hashes"] != source_hashes() or receipt["openapi_sha256"] != digest(OUT / "openapi_snapshot.json"):
        raise ValueError("Specification inputs changed; regenerate")
    if receipt["output_hashes"] != output_hashes():
        raise ValueError("Generated artifacts changed or missing; regenerate")
    rows = operations(read_json(OUT / "openapi_snapshot.json"))
    usecases = read_json(OUT / "use_cases_vi.json")
    usecase_operations(usecases, rows)
    api = Document(OUT / "API_TABLES_FULL_VI.docx")
    uc_doc = Document(OUT / "USE_CASE_SPECIFICATIONS_VI.docx")
    cells = "\n".join(cell.text for t in api.tables for row in t.rows for cell in row.cells)
    for row in rows:
        if row["key"] not in cells or row["description_vi"] not in cells:
            raise ValueError(f"Missing API Word detail: {row['key']}")
    headings = {p.text for p in uc_doc.paragraphs}
    for uc in usecases:
        if uc["id"] + " - " + uc["name"] not in headings:
            raise ValueError(f"Missing use case Word detail: {uc['id']}")
    schemas = read_json(OUT / "openapi_snapshot.json").get("components", {}).get("schemas", {})
    api_headings = {p.text for p in api.paragraphs}
    if any(name not in api_headings for name in schemas):
        raise ValueError("Missing reusable schema in Word appendix")
    diagrams = read_json(OUT / "diagrams/index.json")
    if sorted(u for d in diagrams for u in d["use_cases"]) != sorted(u["id"] for u in usecases):
        raise ValueError("Use-case diagram coverage drift")
    for d in diagrams:
        expected = diagram_source(d["group"], [u for u in usecases if u["group"] == d["group"]])
        if (OUT / "diagrams" / (d["name"] + ".puml")).read_text(encoding="utf-8") != expected:
            raise ValueError("Use-case diagram source drift")
        if any(not (OUT / "diagrams" / (d["name"] + suffix)).is_file() for suffix in [".svg", ".png", ".pdf"]):
            raise ValueError("Missing use-case render")
    return {"operations": len(rows), "urls": receipt["urls"], "use_cases": len(usecases),
            "schemas": receipt["schemas"], "diagrams": len(diagrams), "api_tables": len(api.tables), "usecase_tables": len(uc_doc.tables), "errors": []}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture", action="store_true")
    parser.add_argument("--url", default="http://127.0.0.1:8000/openapi.json")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if args.capture:
        snapshot = capture(args.url)
        print(f"Captured {len(snapshot['paths'])} OpenAPI URLs; route graph matches source.")
        return
    result = verify() if args.check else build()
    print(json.dumps({k: v for k, v in result.items() if k not in {"source_hashes", "output_hashes", "groups"}}, ensure_ascii=True, indent=2))


if __name__ == "__main__":
    main()
