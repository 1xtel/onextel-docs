#!/usr/bin/env python3
"""Build everything about the connectors' own APIs from one place: openapi/connectors/.

openapi/connectors/registry.json lists the connectors; each has an OpenAPI 3.1 spec next to it,
read from that connector's code. The spec's `paths` are the requests a martech platform (or
OneXtel, for delivery reports) sends to the connector; its `webhooks` are the calls the connector
makes back to the platform, each with an `x-error-code-mapping` list.

This script rebuilds, from those files only:
  - collections/onextel-connectors.postman.json   one Postman collection, a folder per connector
  - collections/connectors/<id>.postman.json      the same, one file per connector
  - the "Connector APIs" tab of docs.json (its own tab, after Plugins, so the 150-odd endpoint
    pages stay out of the plugin setup guides' sidebar)
  - the generated table and error-code sections on plugins/connector-apis.mdx

To add a connector (Bloomreach, say): drop its spec in openapi/connectors/, add a line to
registry.json, run this script, commit everything it changed.

    python3 scripts/build-connectors.py          # rebuild
    python3 scripts/build-connectors.py --check  # fail if anything is out of date (CI)
"""

import json
import re
import sys
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "openapi" / "connectors"
COLL_DIR = ROOT / "collections"
PAGE = ROOT / "plugins" / "connector-apis.mdx"
DOCS = ROOT / "docs.json"
NAV_GROUP = "Connector APIs"
NAV_TAB = "Connector APIs"
STATUS_WORDS = ("status", "delivery", "dlr", "failure")
NOT_STATUS = ("reply", "inbound", "click", "suggestion")
NS = uuid.UUID("6f1c1b7e-0b8e-4c3a-9a51-1c0f7e0a0c11")
PLACEHOLDER = re.compile(r"\{\{\s*([A-Za-z][A-Za-z0-9_]{2,})\s*\}\}")


def load_registry():
    return json.loads((SRC / "registry.json").read_text())["connectors"]


def resolve(spec, obj):
    while isinstance(obj, dict) and "$ref" in obj:
        node = spec
        for part in obj["$ref"].lstrip("#/").split("/"):
            node = node[part]
        obj = node
    return obj


def example_of(spec, content):
    """First example in a media-type object, else one built from the schema."""
    content = resolve(spec, content or {})
    if "example" in content:
        return content["example"]
    for ex in (content.get("examples") or {}).values():
        ex = resolve(spec, ex)
        if "value" in ex:
            return ex["value"]
    schema = resolve(spec, content.get("schema") or {})
    return schema.get("example", build_example(spec, schema))


def build_example(spec, schema, depth=0):
    schema = resolve(spec, schema or {})
    if depth > 6:
        return None
    if "example" in schema:
        return schema["example"]
    if "enum" in schema:
        return schema["enum"][0]
    t = schema.get("type")
    if isinstance(t, list):
        t = next((x for x in t if x != "null"), "string")
    if t == "object" or "properties" in schema:
        return {k: build_example(spec, v, depth + 1) for k, v in (schema.get("properties") or {}).items()}
    if t == "array":
        return [build_example(spec, schema.get("items") or {}, depth + 1)]
    return {"integer": 0, "number": 0, "boolean": False}.get(t, "")


def body_of(spec, op):
    rb = resolve(spec, op.get("requestBody") or {})
    content = rb.get("content") or {}
    if not content:
        return None, None
    mime = next(iter(content))
    ex = example_of(spec, content[mime])
    if mime == "application/json" or mime.endswith("+json"):
        return mime, {"mode": "raw", "raw": json.dumps(ex, indent=2, ensure_ascii=False),
                      "options": {"raw": {"language": "json"}}}
    if mime == "application/x-www-form-urlencoded" and isinstance(ex, dict):
        return mime, {"mode": "urlencoded",
                      "urlencoded": [{"key": k, "value": str(v), "type": "text"} for k, v in ex.items()]}
    return mime, {"mode": "raw", "raw": ex if isinstance(ex, str) else json.dumps(ex, indent=2)}


def param_value(spec, p):
    p = resolve(spec, p)
    if "example" in p:
        v = p["example"]
    else:
        v = build_example(spec, p.get("schema") or {})
    return v if isinstance(v, str) else json.dumps(v)


def esc(text):
    """Make free text safe inside an MDX table cell."""
    text = str(text if text is not None else "")
    for a, b in (("&", "&amp;"), ("<", "&lt;"), (">", "&gt;"), ("{", "&#123;"), ("}", "&#125;"), ("|", "\\|")):
        text = text.replace(a, b)
    return " ".join(text.split())


def code(text):
    text = str(text).replace("`", "'").replace("|", "\\|")
    return f"`{text}`"


def mapping_table(mapping, platform):
    rows = [f"| Channel | OneXtel status / code | {platform} status | {platform} code | Meaning |",
            "| --- | --- | --- | --- | --- |"]
    for m in mapping:
        onx = m.get("onextel")
        onx = ", ".join(code(x) for x in onx) if isinstance(onx, list) else code(onx) if onx else "—"
        pcode = m.get("platformCode")
        rows.append(f"| {esc(m.get('channel', ''))} | {onx} | {esc(m.get('platformStatus')) or '—'} | "
                    f"{code(pcode) if pcode not in (None, '') else '—'} | {esc(m.get('meaning', ''))} |")
    return "\n".join(rows)


def request_item(spec, cid, path, method, op, base_var):
    params = [resolve(spec, p) for p in op.get("parameters", [])]
    query = [{"key": p["name"], "value": param_value(spec, p), "description": p.get("description", ""),
              "disabled": not p.get("required", False)} for p in params if p.get("in") == "query"]
    headers = [{"key": p["name"], "value": param_value(spec, p), "description": p.get("description", ""),
                "disabled": not p.get("required", False)} for p in params if p.get("in") == "header"]
    pmap = {p["name"]: param_value(spec, p) for p in params if p.get("in") == "path"}
    mime, body = body_of(spec, op)
    if mime:
        headers.insert(0, {"key": "Content-Type", "value": mime})
    segs = [s for s in path.strip("/").split("/") if s]
    pm_path = [(":" + s[1:-1]) if s.startswith("{") and s.endswith("}") else s for s in segs]
    variables = [{"key": s[1:], "value": pmap.get(s[1:], "")} for s in pm_path if s.startswith(":")]
    raw = "{{" + base_var + "}}/" + "/".join(pm_path)
    if query:
        raw += "?" + "&".join(f"{q['key']}={q['value']}" for q in query if not q["disabled"])
    req = {"method": method.upper(), "header": headers,
           "url": {"raw": raw.rstrip("?"), "host": ["{{" + base_var + "}}"], "path": pm_path,
                   **({"query": query} if query else {}), **({"variable": variables} if variables else {})},
           "description": op.get("description", "")}
    if body:
        req["body"] = body
    item = {"name": op.get("summary") or f"{method.upper()} {path}", "request": req}
    examples = []
    for code, resp in (op.get("responses") or {}).items():
        resp = resolve(spec, resp)
        content = resp.get("content") or {}
        if not content:
            continue
        ex = example_of(spec, content[next(iter(content))])
        examples.append({"name": f"{code} {resp.get('description', '')}".strip(), "originalRequest": req,
                         "status": resp.get("description", ""), "code": int(code) if str(code).isdigit() else 200,
                         "header": [{"key": "Content-Type", "value": next(iter(content))}],
                         "_postman_previewlanguage": "json",
                         "body": ex if isinstance(ex, str) else json.dumps(ex, indent=2, ensure_ascii=False)})
    if examples:
        item["response"] = examples
    return item


def connector_folder(entry, spec):
    cid, name = entry["id"], entry["name"]
    base_var = f"{cid}BaseUrl"
    tag_desc = {t["name"]: t.get("description", "") for t in spec.get("tags", [])}
    folders = {}
    for path, ops in spec.get("paths", {}).items():
        for method, op in ops.items():
            if method not in ("get", "post", "put", "patch", "delete") or op.get("x-excluded"):
                continue
            tag = (op.get("tags") or ["Other"])[0]
            folders.setdefault(tag, []).append(request_item(spec, cid, path, method, op, base_var))
    order = [t["name"] for t in spec.get("tags", [])]
    items = [{"name": t, "description": tag_desc.get(t, ""), "item": folders[t]}
             for t in sorted(folders, key=lambda t: order.index(t) if t in order else 99)]
    hooks = []
    for hname, ops in (spec.get("webhooks") or {}).items():
        for method, op in ops.items():
            if method not in ("get", "post", "put", "patch", "delete"):
                continue
            it = request_item(spec, cid, "/", method, op, f"{cid}PlatformCallbackUrl")
            it["name"] = op.get("summary") or hname
            it["request"]["url"] = {"raw": "{{" + f"{cid}PlatformCallbackUrl" + "}}",
                                    "host": ["{{" + f"{cid}PlatformCallbackUrl" + "}}"]}
            if op.get("x-error-code-mapping"):
                it["request"]["description"] += "\n\n### Error code mapping\n\n" + mapping_table(
                    op["x-error-code-mapping"], name)
            hooks.append(it)
    if hooks:
        items.append({"name": f"Callbacks the connector sends to {name}",
                      "description": f"Reference copies of what the connector posts back to {name}. "
                                     f"Set `{cid}PlatformCallbackUrl` to a test receiver (for example a "
                                     "webhook.site URL) to replay one; never point them at a customer's "
                                     "production endpoint.",
                      "item": hooks})
    server = (spec.get("servers") or [{"url": "https://connector.example.com"}])[0]
    url = server["url"]
    for k, v in (server.get("variables") or {}).items():
        url = url.replace("{" + k + "}", v.get("default", ""))
    variables = [{"key": base_var, "value": url.rstrip("/")},
                 {"key": f"{cid}PlatformCallbackUrl", "value": "https://webhook.site/your-test-id"}]
    desc = spec.get("info", {}).get("description", "")
    status = entry.get("status")
    if status and status != "Live":
        desc = f"**{status}.** " + desc
    desc += f"\n\nSpec version {spec.get('info', {}).get('version', '')}, read from {entry.get('repo', '')}."
    return {"name": name, "description": desc, "item": items}, variables


def collection(name, desc, folders, variables, seed):
    seen, found = {v["key"] for v in variables}, set()
    PLACEHOLDER.sub(lambda m: found.add(m.group(1)) or "", json.dumps(folders))
    variables = variables + [{"key": k, "value": ""} for k in sorted(found - seen)]
    return {"info": {"_postman_id": str(uuid.uuid5(NS, seed)), "name": name, "description": desc,
                     "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json"},
            "item": folders, "variable": variables}


def check_spec(entry, spec):
    problems = []
    if not str(spec.get("openapi", "")).startswith("3.1"):
        problems.append("openapi must be 3.1.x (webhooks need it)")
    for hname, ops in (spec.get("webhooks") or {}).items():
        for method, op in ops.items():
            if method in ("get", "post", "put", "patch") and any(w in hname.lower() for w in STATUS_WORDS) \
                    and not any(w in hname.lower() for w in NOT_STATUS) \
                    and not op.get("x-error-code-mapping"):
                problems.append(f"webhook {hname} reports status but has no x-error-code-mapping")
    return [f"{entry['id']}: {p}" for p in problems]


def nav_group(registry):
    pages = ["plugins/connector-apis"]
    for e in registry:
        g = {"group": e["name"], "openapi": {"source": f"openapi/connectors/{e['spec']}",
                                             "directory": f"plugins/api/{e['id']}"}}
        if e.get("status") and e["status"] != "Live":
            g["tag"] = e["status"]
        pages.append(g)
    return {"group": NAV_GROUP, "pages": pages}


def page_sections(registry, specs):
    rows = ["| Connector | Status | Requests to the connector | Callbacks to the platform | Setup guide | Collection |",
            "| --- | --- | :---: | :---: | --- | --- |"]
    for e in registry:
        s = specs[e["id"]]
        n_ops = sum(1 for ops in s.get("paths", {}).values() for m, op in ops.items()
                    if m in ("get", "post", "put", "patch", "delete") and not op.get("x-excluded"))
        n_hooks = len(s.get("webhooks") or {})
        guide = f"[{e['name']} setup]({e['page']})" if e.get("page") else "Not published yet"
        rows.append(f"| {e['name']} | {e.get('status', '')} | {n_ops} | {n_hooks} | {guide} | "
                    f"[Download](/collections/connectors/{e['id']}.postman.json) |")
    table = "\n".join(rows)
    maps = []
    for e in registry:
        s = specs[e["id"]]
        blocks = []
        for hname, ops in (s.get("webhooks") or {}).items():
            for method, op in ops.items():
                if op.get("x-error-code-mapping"):
                    blocks.append(f"**{op.get('summary') or hname}**\n\n" +
                                  mapping_table(op["x-error-code-mapping"], e["name"]))
        if blocks:
            maps.append(f'<Accordion title="{e["name"]}">\n\n' + "\n\n".join(blocks) + "\n\n</Accordion>")
    errors = "<AccordionGroup>\n\n" + "\n\n".join(maps) + "\n\n</AccordionGroup>" if maps else "_No mappings yet._"
    return table, errors


def replace_between(text, name, body):
    start, end = f"{{/* generated:{name} */}}", f"{{/* end generated:{name} */}}"
    pat = re.compile(re.escape(start) + r".*?" + re.escape(end), re.S)
    if not pat.search(text):
        raise SystemExit(f"{PAGE.name}: missing markers for {name}")
    return pat.sub(lambda _: f"{start}\n\n{body}\n\n{end}", text)


def main():
    check = "--check" in sys.argv
    registry = load_registry()
    specs, problems = {}, []
    for e in registry:
        p = SRC / e["spec"]
        if not p.exists():
            problems.append(f"{e['id']}: {p.relative_to(ROOT)} is missing")
            continue
        specs[e["id"]] = json.loads(p.read_text())
        problems += check_spec(e, specs[e["id"]])
    if problems:
        raise SystemExit("\n".join(problems))

    outputs = {}
    all_folders, all_vars = [], []
    for e in registry:
        folder, variables = connector_folder(e, specs[e["id"]])
        all_folders.append(folder)
        all_vars += variables
        outputs[COLL_DIR / "connectors" / f"{e['id']}.postman.json"] = collection(
            f"OneXtel {e['name']} connector", folder["description"], folder["item"], variables, e["id"])
    outputs[COLL_DIR / "onextel-connectors.postman.json"] = collection(
        "OneXtel connectors",
        "Requests a martech platform sends to each OneXtel connector, and the callbacks each connector "
        "sends back. Built from openapi/connectors/ by scripts/build-connectors.py; do not edit by hand.\n\n"
        "Fill in the `<connector>BaseUrl` variables for the environment you are testing, and the "
        "API key variables with test keys only.",
        all_folders, all_vars, "all")

    docs = json.loads(DOCS.read_text())
    tabs = docs["navigation"]["tabs"]
    plugins = next(t for t in tabs if t["tab"] == "Plugins")
    # The group used to live inside the Plugins tab; take it out if it is still there.
    plugins["pages"] = [g for g in plugins["pages"] if not (isinstance(g, dict) and g.get("group") == NAV_GROUP)]
    group = nav_group(registry)
    tab = next((t for t in tabs if t["tab"] == NAV_TAB), None)
    if tab is None:
        tab = {"tab": NAV_TAB}
        tabs.insert(tabs.index(plugins) + 1, tab)
    tab["pages"] = group["pages"]

    table, errors = page_sections(registry, specs)
    page = replace_between(replace_between(PAGE.read_text(), "table", table), "errors", errors)

    rendered = {path: json.dumps(obj, indent=2, ensure_ascii=False) + "\n" for path, obj in outputs.items()}
    rendered[DOCS] = json.dumps(docs, indent=2, ensure_ascii=False) + "\n"
    rendered[PAGE] = page
    stale = [p for p, text in rendered.items() if not p.exists() or p.read_text() != text]
    if check:
        if stale:
            raise SystemExit("Out of date, run python3 scripts/build-connectors.py:\n  " +
                             "\n  ".join(str(p.relative_to(ROOT)) for p in stale))
        print("Connector outputs are up to date.")
        return
    for p in stale:
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(rendered[p])
        print("wrote", p.relative_to(ROOT))
    if not stale:
        print("Nothing to change.")


if __name__ == "__main__":
    main()
