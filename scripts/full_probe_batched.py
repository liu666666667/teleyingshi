#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""分批全量探活：每批 500 个「未探过」的站，跑完合并进 sites_probe.json。

runner 上一次跑不完 5000 站（超时/内存），改成循环分批：
每批过滤出「sites_probe.json 里没有记录的站」写临时文件，
调用 probe_sites.py --input 临时文件 --only http --limit 0，
结果自动 carry 合并（probe 脚本自带历史行保留逻辑）。
"""
import json
import os
import subprocess
import sys

BATCH = 500
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

with open("tvbox.json", encoding="utf-8") as f:
    all_sites = json.load(f).get("sites") or []

probed = set()
probe_path = "probe/sites_probe.json"
if os.path.exists(probe_path):
    try:
        with open(probe_path, encoding="utf-8") as f:
            prev = json.load(f)
        for s in prev.get("sites") or []:
            if s.get("api"):
                probed.add(s["api"])
    except (OSError, json.JSONDecodeError):
        pass

remaining = [s for s in all_sites
             if s.get("type") in (0, 1)
             and isinstance(s.get("api"), str)
             and s["api"].startswith("http")
             and s["api"] not in probed]
print("[batched-probe] 总数 %d，已探 %d，待探 %d" % (
    len(all_sites), len(probed), len(remaining)), flush=True)

batches = [remaining[i:i + BATCH] for i in range(0, len(remaining), BATCH)]
for idx, batch in enumerate(batches, 1):
    tmp = "probe/_batch_input.json"
    os.makedirs("probe", exist_ok=True)
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump({"spider": "", "sites": batch}, f, ensure_ascii=False)
    print("[batched-probe] 批 %d/%d（%d 站）" % (
        idx, len(batches), len(batch)), flush=True)
    r = subprocess.run(
        [sys.executable, "scripts/probe_sites.py",
         "--input", tmp, "--out", probe_path, "--only", "http", "--limit", "0"],
        capture_output=True, text=True, timeout=1500)
    tail = (r.stdout or "").strip().splitlines()[-3:] if r.stdout else []
    for line in tail:
        print("  " + line, flush=True)
    if r.returncode != 0:
        print("[batched-probe] 批 %d 失败：%s" % (
            idx, (r.stderr or "")[-200:]), flush=True)
    # 重新加载已探集合
    probed = set()
    if os.path.exists(probe_path):
        try:
            with open(probe_path, encoding="utf-8") as f:
                for s in json.load(f).get("sites") or []:
                    if s.get("api"):
                        probed.add(s["api"])
        except (OSError, json.JSONDecodeError):
            pass

print("[batched-probe] 完成", flush=True)
