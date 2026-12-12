#!/usr/bin/env python3
"""从测速输出中抽出 proxies 段, 生成最终的 front.yaml(多行展开式)。

用法: python3 tools/extract_proxies.py tested.yaml front.yaml [--max 1500]
"""
import sys

import yaml


def ordered(p):
    out = {}
    for k in ("name", "type"):
        if k in p:
            out[k] = p[k]
    for k, v in p.items():
        if k not in out:
            out[k] = v
    return out


def node_block(p):
    dumped = yaml.safe_dump([ordered(p)], allow_unicode=True, default_flow_style=False,
                            sort_keys=False, width=100000).rstrip("\n")
    lines = dumped.split("\n")
    out = ["  " + lines[0]]
    for line in lines[1:]:
        out.append("  " + line)
    return "\n".join(out)


def main():
    src, dst = sys.argv[1], sys.argv[2]
    limit = 1500
    if "--max" in sys.argv:
        limit = int(sys.argv[sys.argv.index("--max") + 1])

    with open(src, encoding="utf-8") as f:
        doc = yaml.safe_load(f.read().lstrip("\ufeff"))
    if not isinstance(doc, dict):
        sys.exit("bad input yaml")
    nodes = [p for p in (doc.get("proxies") or [])
             if isinstance(p, dict) and p.get("type") and p.get("server") and p.get("port")]
    if len(nodes) < 20:
        sys.exit("only %d alive nodes, keep last good output" % len(nodes))
    nodes = nodes[:limit]

    with open(dst, "w", encoding="utf-8", newline="\n") as f:
        f.write("proxies:\n")
        for p in nodes:
            f.write(node_block(p) + "\n")

    types = {}
    for p in nodes:
        types[p["type"]] = types.get(p["type"], 0) + 1
    print("wrote %d nodes -> %s  %s" % (len(nodes), dst, types))


if __name__ == "__main__":
    main()
