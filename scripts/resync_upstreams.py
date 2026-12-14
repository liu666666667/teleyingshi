#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""定期重落地三个上游源（sha256 变化检测，源变了才更新）。

CI 每周跑：拉源项目最新配置 → 转标准 sites[] 格式 → 与本地落地文件
sha256 对比，变化才写文件 + git 提交推送。源没变则零操作。
"""
import hashlib
import json
import os
import subprocess
import urllib.request

# (落地名, 源仓库, 源路径, 格式, 落地路径)
SOURCES = [
    ("awesome-zhuiju-free", "laoma528/awesome-zhuiju-free",
     "resources/resources.json", "resources",
     "deps/external/awesome-zhuiju-free.json"),
    ("lubin", "lubin776/tvbox-api-backup",
     "apilinks.txt", "apilinks",
     "deps/external/lubin.txt"),
    ("ysc", "Lightconer/tvbox-ysc-config",
     "config/sources.json", "sources",
     "deps/external/ysc.json"),
]


def fetch(repo, path):
    for base in ("https://cdn.jsdelivr.net/gh/%s/main/%s",
                 "https://raw.githubusercontent.com/%s/main/%s"):
        url = base % (repo, path)
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "resync"})
            with urllib.request.urlopen(req, timeout=30) as resp:
                return resp.read()
        except Exception:
            continue
    raise RuntimeError("下载失败 %s/%s" % (repo, path))


def to_sites(raw, fmt):
    text = raw.decode("utf-8", errors="replace")
    sites = []
    if fmt == "resources":
        data = json.loads(text)
        for item in data.get("resources", []):
            name = str(item.get("name") or "").strip()
            url = str(item.get("url") or "").strip()
            if name and url.startswith("http"):
                uname = "zj-" + name  # 唯一 key，避免撞名被合并丢弃
                sites.append({"key": uname, "name": uname, "type": 1,
                              "api": url, "searchable": 1, "quickSearch": 1,
                              "filterable": 1})
    elif fmt == "sources":
        data = json.loads(text)
        for item in data.get("sources", []):
            name = str(item.get("name") or item.get("id") or "").strip()
            for u in (item.get("urls") or []):
                if str(u).startswith("http"):
                    sites.append({"key": name, "name": name, "type": 1,
                                "api": str(u), "searchable": 1,
                                "quickSearch": 1, "filterable": 1})
    elif fmt == "apilinks":
        for line in text.splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            parts = [p.strip() for p in line.split(",")]
            name = parts[0]
            for u in parts[1:]:
                if u.startswith("http"):
                    sites.append({"key": name, "name": name, "type": 1,
                                "api": u, "searchable": 1, "quickSearch": 1,
                                "filterable": 1})
    return {"spider": "", "sites": sites}


def main():
    changed = []
    for name, repo, path, fmt, dest in SOURCES:
        try:
            raw = fetch(repo, path)
            doc = to_sites(raw, fmt)
        except Exception as e:
            print("[resync] %s 拉取失败：%s" % (name, e))
            continue
        new_text = json.dumps(doc, ensure_ascii=False, indent=1)
        new_sha = hashlib.sha256(new_text.encode("utf-8")).hexdigest()
        old_sha = ""
        if os.path.isfile(dest):
            with open(dest, "r", encoding="utf-8") as f:
                old_sha = hashlib.sha256(f.read().encode("utf-8")).hexdigest()
        if new_sha == old_sha:
            print("[resync] %s 无变化（%d 站）" % (name, len(doc["sites"])))
            continue
        os.makedirs(os.path.dirname(dest) or ".", exist_ok=True)
        with open(dest, "w", encoding="utf-8") as f:
            f.write(new_text)
        changed.append((name, len(doc["sites"])))
        print("[resync] %s 已更新（%d 站）" % (name, len(doc["sites"])))

    if not changed:
        print("[resync] 全部无变化，无需提交")
        return
    subprocess.run(["git", "config", "user.name", "github-actions"], check=True)
    subprocess.run(["git", "config", "user.email",
                    "actions@users.noreply.github.com"], check=True)
    subprocess.run(["git", "add", "-A"], check=True)
    subprocess.run(["git", "commit", "-m",
                   "resync: 上游源变化重落地（%s）"
                   % ",".join(n for n, _ in changed)], check=True)
    subprocess.run(["git", "push"], check=True)
    print("[resync] 已提交推送")


if __name__ == "__main__":
    main()
