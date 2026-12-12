#!/usr/bin/env python3
"""分片并行运行 clash-speedtest, 把结果合并回一个文件。

clash-speedtest 本身是串行测节点的, 5000+ 节点会跑几小时。
这里把节点切成 N 份, 同时起 N 个进程, 再把各自的 -output 合并。

用法:
  python3 tools/run_sharded.py in.yaml out.yaml --shards 24 -- -fast -timeout 3s -max-latency 1200ms
"""
import os
import subprocess
import sys
import tempfile

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))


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


def write_cfg(path, nodes):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("mixed-port: 7890\nmode: rule\nlog-level: silent\nproxies:\n")
        for p in nodes:
            f.write(node_block(p) + "\n")


def read_nodes(path):
    with open(path, encoding="utf-8") as f:
        doc = yaml.safe_load(f.read().lstrip("\ufeff"))
    if not isinstance(doc, dict):
        return []
    return [p for p in (doc.get("proxies") or [])
            if isinstance(p, dict) and p.get("type") and p.get("server") and p.get("port")]


def main():
    if "--" not in sys.argv:
        sys.exit("usage: run_sharded.py in.yaml out.yaml --shards N -- <clash-speedtest args>")
    i = sys.argv.index("--")
    main_args = sys.argv[1:i]
    st_args = sys.argv[i + 1:]

    src, dst = main_args[0], main_args[1]
    shards = 24
    if "--shards" in main_args:
        shards = int(main_args[main_args.index("--shards") + 1])

    nodes = read_nodes(src)
    if not nodes:
        sys.exit("no nodes in %s" % src)
    shards = max(1, min(shards, len(nodes)))

    tmp = tempfile.mkdtemp(prefix="shard-")
    procs, out_files = [], []
    for n in range(shards):
        chunk = nodes[n::shards]
        if not chunk:
            continue
        cin = os.path.join(tmp, "in_%02d.yaml" % n)
        cout = os.path.join(tmp, "out_%02d.yaml" % n)
        write_cfg(cin, chunk)
        log = open(os.path.join(tmp, "log_%02d.txt" % n), "w", encoding="utf-8")
        cmd = ["clash-speedtest", "-c", cin, "-output", cout] + st_args
        procs.append(subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT))
        out_files.append(cout)

    for p in procs:
        p.wait()
    codes = [p.returncode for p in procs]
    print("shard exit codes: %s" % codes)

    results, seen = [], set()
    for cout in out_files:
        if not os.path.exists(cout) or os.path.getsize(cout) == 0:
            continue
        for p in read_nodes(cout):
            k = (str(p.get("name")), str(p.get("server")), str(p.get("port")))
            if k in seen:
                continue
            seen.add(k)
            results.append(p)

    print("tested nodes: %d / %d" % (len(results), len(nodes)))
    if not results:
        sys.exit("all shards produced nothing")
    write_cfg(dst, results)


if __name__ == "__main__":
    main()
