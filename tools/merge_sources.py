#!/usr/bin/env python3
"""合并多个 Clash 订阅源并去重。

用法: python3 tools/merge_sources.py sources.txt merged.yaml [--per-source 350]
"""
import re
import sys
import urllib.request

import yaml

UA = "clash-verge/v2.0.0"
NOISE = re.compile(r"剩余|流量|官网|到期|套餐|过期|重置|购买|捐赠|群|频道|机场|订阅|更新|公告", re.I)


def fetch(url, timeout=120):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def parse_proxies(raw):
    text = raw.decode("utf-8", "replace").lstrip("\ufeff")
    if "proxies:" not in text:
        return []
    try:
        doc = yaml.safe_load(text)
    except Exception as e:
        print("  yaml error: %s" % str(e).splitlines()[0])
        return []
    if not isinstance(doc, dict):
        return []
    out = []
    for p in doc.get("proxies") or []:
        if not isinstance(p, dict):
            continue
        if not (p.get("type") and p.get("server") and p.get("port")):
            continue
        if NOISE.search(str(p.get("name") or "")):
            continue
        out.append(p)
    return out


def key_of(p):
    return (
        str(p.get("type")),
        str(p.get("server")),
        str(p.get("port")),
        str(p.get("uuid") or p.get("password") or ""),
        str(p.get("cipher") or ""),
        str(p.get("network") or ""),
        str(p.get("servername") or p.get("sni") or ""),
    )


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
    return "\n".join(["  " + lines[0]] + ["  " + line for line in lines[1:]])


def main():
    src_file, out_file = sys.argv[1], sys.argv[2]
    per_source = 350
    if "--per-source" in sys.argv:
        per_source = int(sys.argv[sys.argv.index("--per-source") + 1])

    urls = [u.strip() for u in open(src_file, encoding="utf-8")
            if u.strip() and not u.strip().startswith("#")]

    seen, merged = set(), []
    for url in urls:
        try:
            ps = parse_proxies(fetch(url))
        except Exception as e:
            print("SKIP %s (%s)" % (url, e))
            continue
        added = 0
        for p in ps:
            k = key_of(p)
            if k in seen:
                continue
            seen.add(k)
            merged.append(p)
            added += 1
            if per_source and added >= per_source:
                break
        print("OK   %s -> %d nodes (%d kept)" % (url, len(ps), added))

    names = {}
    for p in merged:
        n = str(p.get("name") or p.get("server"))
        if n in names:
            names[n] += 1
            p["name"] = "%s #%d" % (n, names[n])
        else:
            names[n] = 1

    with open(out_file, "w", encoding="utf-8", newline="\n") as f:
        f.write("mixed-port: 7890\nmode: rule\nlog-level: silent\nproxies:\n")
        for p in merged:
            f.write(node_block(p) + "\n")

    print("TOTAL %d candidates -> %s" % (len(merged), out_file))
    if len(merged) < 50:
        sys.exit("too few nodes, abort")


if __name__ == "__main__":
    main()
