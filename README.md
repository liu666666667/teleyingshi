
# teleyingshi · 视频源订阅站（精简 fork）

> `hebijunge/tvbox-config` 的精简 fork（GitHub Import 导入）。采集 → 实测 → 画质池 → 分客户端发布，全套流水线保留；仓库做了瘦身。

## 精简说明

- 导入后删除冗余目录：`deps/auto/`（整仓收藏 3.1GB）、`raw/`、`snapshot/`、`raw-vod/`——40,581 → 5,745 文件（约 861MB）；
- 保留流水线依赖：`deps/external/`（上游快照兜底）、`state/`（画质池/存活校验事实源）、`probe/`（实测证据）、`dist/`（产物）、`scripts/`、`rules/`、`config/`；
- adult 隔离通路（`adult*.json`、`adult_live_channels/` 等）原样保留，不进主产物。

## 流水线逻辑

```
config/upstreams.json（上游清单，现为本地快照兜底）
   ↓ 采集 scripts/fetch_merge.py
   质量门槛（字节+sha256）→ 合并去重（key 仲裁 + api/ext 指纹）→ 站点验活（连续失败才剔除，自动回捞）
   ↓ 实测 scripts/probe_sites.py（L1 接口 / L2 搜索 / L3 出片；js/csp 静态降级）
   ↓ 门禁 scripts/config_validate.py + rules/gate_criteria.json（字段/引用/名称清洗；成人零泄漏一票否决）
   ↓ 排序 scripts/rank_sites.py（分类块 → 实测可搜 → 延迟升序）
   ↓ 分版 scripts/build_dist_versions.py（离线：推荐/画质池按存活校验，全量按 probe 证据换血）
dist/ecosystems/<客户端>/*.json（7 客户端 × 推荐/全量/1080P/720P/SD）
   ↓ Pages 发布（GitHub Pages 托管 dist/）
订阅站 https://liu666666667.github.io/teleyingshi/
```

## 发现系统（自动找新源）

```
scripts/discover_upstreams.py（GitHub 搜索新配置仓库）
→ radar/discovered.json → scripts/evaluate_candidates.py（独有度评估，防重复灌水）
→ candidate_upstreams.json 候选池（每周 radar.yml 自动跑）
→ 人工确认后收编进 config/upstreams.json（绝不自动收编）
```

## 直播源（lives/）

8 个分类直播频道列表（txt，影视仓直播栏直接吃）：

| 源 | 文件 |
|---|---|
| 央视 | `lives/live_cctv.txt` |
| 卫视 | `lives/live_weishi.txt` |
| 港台 | `lives/live_gangtai.txt` |
| 组播 | `lives/live_multicast.txt` |
| 精准 | `lives/live_precise.txt` |
| 其他 | `lives/live_other.txt` |
| 全量 | `lives/live_all.txt` |
| 聚合 | `lives/live.txt` |

## 导航页结构（index.html）

```
通道切换（默认 GitHub Pages；ghproxy / raw / jsDelivr 随时切换，全页地址跟随）
点播区（客户端页签：TVBox / 影视仓 / FongMi / OK影视 / PickTV / ZyPlayer / MarcoMovie / 猫影视
        × 推荐 / 全量 / 1080P / 720P / SD 卡片，跟随通道）
直播区（8 张直播源卡片，跟随通道；「复制链接」复制当前通道地址）
口径说明
```

- 通道机制：所有卡片地址由顶部按钮动态生成（`route` 变量 + `url()` 拼接），切通道即全页换地址；
- 直播卡片「打开」链接初始为 Pages 真实地址（JS 不跑也能点开），切通道时 JS 更新；
- 含本地 deps 的版本（DRPY/Spider/CatVod）走 raw/jsDelivr/ghproxy；CMS-only 可用 Pages。

## 数据流

```
upstreams.json ──fetch_merge──> tvbox.json ──probe──> probe/*.json
      │                            └─config_validate──> exports/config_quality.json
      └─discover──> radar/discovered.json ──evaluate──> candidate_eval.json
                       └─(人工确认)─> 收编进 upstreams.json
      probe + state/quality_pools ──build_dist──> dist/ecosystems/<客户端>/*.json ──Pages──> 订阅站
```

---


## 工作流（16 个）

### 主流水线

| 工作流 | 做什么 | 触发 |
|---|---|---|
| `daily.yml`（40+ 步） | 主流水线：拉上游 → 合并去重 → 探活（L1/L2/L3）→ 依赖审计 → 分版（7 客户端 × 推荐/全量/画质池）→ 成人零泄漏门禁 → 发布 → CDN 预热 → 抽样监控 | 每天 20:00（北京）+ push 代码变更 |
| `radar.yml` | 发现系统：GitHub 五路搜索新上游 → 打分 → 候选池（不自动收编） | 每周一 |
| `resync.yml` | 三个上游源定期重落地（sha256 变化检测，源变了才更新） | 每周一 09:00（北京） |

### 直播线

| 工作流 | 做什么 | 触发 |
|---|---|---|
| `live-validate.yml` | 直播源验活（频道级测速） | 每 6 小时 |
| `live-speedtest.yml` | 直播测速优选（分类测速，快的在前） | 每天 4 次（分片） |
| `live-prune.yml` | 直播死源剔除（只剔 404 确定性死源） | 已暂停（仅手动） |

### 质检与门禁

| 工作流 | 做什么 | 触发 |
|---|---|---|
| `validate.yml` | 配置校验（字段/引用/名称清洗） | 每天 00:30（北京） |
| `quality-audit.yml` | 周度画质审计：实测 CMS 候选刷新画质池（1080P/720P/SD 事实源） | 每周日 11:00（北京） |
| `ci-triage.yml` | CI 失败分诊（失败步骤归类） | 流水线完成后自动 |
| `pr-check.yml` | PR 检查（改依赖/核心脚本时） | pull_request |
| `adult-probe.yml` | 成人隔离通路探测（不进主产物） | 每周六 10:23（北京） |

### 发布与运维

| 工作流 | 做什么 | 触发 |
|---|---|---|
| `pages.yml` | Pages 部署（dist 产物 → 订阅站） | daily 完成后 + dist/index 变更 push |
| `issue-to-pr.yml` | issue 收录的上游自动转 PR（人工审核后收编） | issue 开启 |
| `rollback.yml` | 回滚到指定版本 | 手动 |
| `repo-slim.yml` | 仓库瘦身：重写 git 历史剥离大目录（删文件后体积才真降） | 手动 |
| `case-collision-migrate.yml` | 站点 key 大小写冲突迁移（一次性） | 手动 |

**结论**：16 个里 11 个自动定时/事件触发，无需人工；4 个手动（瘦身/回滚/迁移/暂停的直播清理），出问题或想瘦身时才点。

---

以下为导入仓库的原始文档（自引用已改为 teleyingshi 自身）：

# tvbox-config · 视频源订阅与分客户端版本

把全网视频源做成**可验证、可订阅、按客户端分版**的仓库：采集 → 实测 → 目录 → 按软件出配置 → Pages 订阅站。

- **订阅站**：https://liu666666667.github.io/teleyingshi/ecosystems/
- **主站导航**：https://liu666666667.github.io/teleyingshi/
- **当前版本基线**：2026-12-09 实测（CMS + Spider/CSP + DRPY；成人线单独维护，不在此仓库发布）

## 快速订阅

### TVBox / 影视仓 / FongMi / OK影视 / PickTV / ZyPlayer / MarcoMovie

推荐版（4 站：巨量 / 木吉 / 大众 / 金鹰，均有分类 + 搜索；2026-12-12 实测替换超时的西瓜）：

```text
https://ghproxy.net/https://raw.githubusercontent.com/liu666666667/teleyingshi/main/dist/ecosystems/tvbox/video-recommended.json
```

全量版（149 站：CMS + DRPY + Spider）：

```text
https://ghproxy.net/https://raw.githubusercontent.com/liu666666667/teleyingshi/main/dist/ecosystems/tvbox/video-full.json
```

按画质备选池（按实测分辨率分档；池内站点名已改为 `1080P①` / `720P①` / `SD①`，按码率+起播排序）：

- 1080P（4 站，2026-12-12 全量实测刷新）：`dist/ecosystems/tvbox/video-1080p.json`
- 720P（4 站，2026-12-12 全量实测刷新）：`dist/ecosystems/tvbox/video-720p.json`
- SD（49 站）：`dist/ecosystems/tvbox/video-sd.json`

猫影视 CatVod 画质池：`dist/ecosystems/catvod/catvod-720p.json`（4 站）、`dist/ecosystems/catvod/catvod-sd.json`（49 站）。

4K 池暂缺：本轮 25 个 4K 命名源 + 6 个 CMS 用《流浪地球2》复测，未出现 2160p（最高 1080x608），暂不建 4K 池。

把 `tvbox` 换成 `yingcang` / `fongmi` / `ok` / `picktv` / `zyplayer` / `marcomovie` 即可得到对应客户端版本：

| 客户端 | 推荐版 | 全量版 |
|---|---|---|
| TVBox / TVBoxOSC | `dist/ecosystems/tvbox/video-recommended.json` | `dist/ecosystems/tvbox/video-full.json` |
| 影视仓 | `dist/ecosystems/yingcang/video-recommended.json` | `dist/ecosystems/yingcang/video-full.json` |
| FongMi / 蜂蜜影视 | `dist/ecosystems/fongmi/video-recommended.json` | `dist/ecosystems/fongmi/video-full.json` |
| OK影视 | `dist/ecosystems/ok/video-recommended.json` | `dist/ecosystems/ok/video-full.json` |
| PickTV | `dist/ecosystems/picktv/video-recommended.json` | `dist/ecosystems/picktv/video-full.json` |
| ZyPlayer | `dist/ecosystems/zyplayer/video-recommended.json` | `dist/ecosystems/zyplayer/video-full.json` |
| MarcoMovie | `dist/ecosystems/marcomovie/video-recommended.json` | `dist/ecosystems/marcomovie/video-full.json` |

多线路同构，把上面的 ghproxy 前缀替换即可：

```text
https://raw.githubusercontent.com/liu666666667/teleyingshi/main/dist/ecosystems/tvbox/video-recommended.json
https://cdn.jsdelivr.net/gh/liu666666667/teleyingshi@main/dist/ecosystems/tvbox/video-recommended.json
https://liu666666667.github.io/teleyingshi/ecosystems/tvbox/video-recommended.json
```

> 含 DRPY / Spider / CatVod 的版本依赖仓内 `deps/`：请优先 ghproxy / raw / jsDelivr。Pages 通道不带 `deps/`，只适合 CMS-only 版本。

### 猫影视 CatVod（仅 Spider/CSP）

```text
https://ghproxy.net/https://raw.githubusercontent.com/liu666666667/teleyingshi/main/dist/ecosystems/catvod/catvod-global-c5.json
https://ghproxy.net/https://raw.githubusercontent.com/liu666666667/teleyingshi/main/dist/ecosystems/catvod/catvod-global-c3plus.json
```

- 全局 C5：77 站；全局 C3+：130 站。
- 单站自带 jar 的源另出 per-jar 分组，索引：`dist/ecosystems/catvod/index.json`。
- CatVod **不吃 CMS JSON/XML 和 DRPY**；全局版用 `tvbox.json` 顶层 spider，发布时需连同 `deps/` 托管。

## 源形式与版本

| 形式 | 说明 | 产物 |
|---|---|---|
| CMS JSON（type1） | 标准 `api.php/provide/vod`，`ac=list/detail` | `dist/cms/cms-json.json` |
| CMS XML（type0） | `<rss><list><video>`，字段名可能不同 | `dist/cms/cms-xml.json` |
| Spider/CSP（type3） | 真机五关；C5/C3+ | `dist/spider/spider-c5.json`、`spider-c3plus.json` |
| DRPY 本地 JS | Node 沙箱五关；D5/D3+ | `dist/drpy/drpy-d5.json`、`drpy-full.json` |
| 总视频 | CMS + DRPY + Spider 合成 | `dist/video/video-recommended.json`、`video-full.json` |
| 客户端分版 | 按软件目录 | `dist/ecosystems/<client>/` |

版本索引：`dist/ecosystems/index.json`；CMS 目录：`dist/cms/catalog.json`。

## 质量口径

- **只认实测**：不是 HTTP 200 就算可用；CMS 走搜索 → 详情 → 取链 → 媒体探测；Spider/CSP 走真机五关；DRPY 走 Node 沙箱五关。
- **画质/速度**：媒体用 ffprobe 实测分辨率/码率，首片测速度比与起播；画质随片源变化，目录标“最高实测/典型”，不外推全站。
- **推荐版**只放通过「分类 + 搜索」实测的 CMS 站，画质分级见全量；**全量版**包含 DRPY/Spider/短剧等更多源，type 语义与能力因客户端而异，体感可能参差。
- **成人线单独维护**，不进入本仓库版本；如发现源名干净但内容涉黄，直接剔除。
- **安全**：jar/js/py 都是可执行代码，只收可信来源；公共推荐不自动加载陌生 spider 包。

## 仓库结构

```text
dist/                     按形式 + 按客户端生成的订阅版本
  cms/                    CMS JSON/XML
  spider/                 Spider/CSP
  drpy/                   DRPY
  video/                  总视频
  ecosystems/             按客户端（tvbox/yingcang/fongmi/ok/picktv/zyplayer/marcomovie/catvod）
sources/cms/              CMS 源记录（form/role/evidence）
scripts/build_*           目录/版本生成器
probe/                    实测证据（sites/csp/drpy 等）
deps/                     jar/js/json 依赖（本地路径，供订阅配置引用）
exports/                  旧版健康分层导出
lives/                    直播源
tvbox.json / vod.json …   旧版全量配置
```

## 更新方式

- **推荐版 / 1080P / 720P**：由每日 CI 调用 `scripts/build_dist_versions.py`，以 `state/quality_pools.json`（质量审计事实源）重建，并按 `state/sites_state.json` 剔除死源，报告见 `state/dist_build_report.json`；全量版按 `probe/csp_probe`（CSP C3+）与 `probe/drpy_probe`（DRPY D3+）逐站校验、同位补血；SD 暂按上版复制。
- 旧版 `tvbox.json` / `vod.json` / `live.json` / `exports/` 仍由每日 CI 管线维护。
- **周度审计**：`quality-audit.yml` 每周日实测 CMS 候选并刷新 `state/quality_pools.json`（留证 `state/quality_audit.json`）；CSP/DRPY 画质实测仍由本地设备审计后提交。
- **池下限告警**：每日构建后 `dist_health_alert.py` 检查推荐/1080P/720P 数量，不足自动开 issue，恢复自动关闭。
- 画质池的实测证据与刷新记录见 `docs/quality-audit-20261212.md`。
- Pages 发布：`.github/workflows/pages.yml` 自动发布 `dist/ecosystems` 与订阅页；修改 `dist/**` 或 `ecosystems/**` 会触发。

## 旧版订阅（兼容保留）

- 推荐：`tvbox_recommended.json`（实测可连通）
- 全量：`tvbox.json`
- 点播/直播/短剧：`vod.json` / `live.json` / `short.json`
- 健康分层：`exports/healthy.json`、`exports/usable.json`、`exports/all.json`
- 状态：`status.json`；上游校验：`checks.json`

## 上游可用性（自动回写）

<!-- availability:start -->
| 上游 | 状态 | 字节数 | 指纹 | 连续失败 | 最近通过 |
|------|------|--------|------|----------|----------|
| feishu-sync | 🟢 可用 | 1294552 | `9171aa70e4c2` | 0 | 2026-12-19 04:39:46 |
| juhe-tvapi | 🟢 可用 | 47345 | `0faa16e2daec` | 0 | 2026-12-19 04:39:46 |
| qist/jsm | 🟢 可用 | 41694 | `ff8b5fdc1e0f` | 0 | 2026-12-19 04:39:46 |
| qist/js | 🚫 黑名单 | - | `-` | 0 | 2026-09-20 06:58:54 |
| qist/dianshi | 🟢 可用 | 40997 | `ab3feffd9189` | 0 | 2026-12-19 04:39:46 |
| qist/fty | 🟢 可用 | 11611 | `ef96d2a438a9` | 0 | 2026-12-19 04:39:46 |
| qist/XYQ | 🟢 可用 | 19018 | `bce6b21e1c9b` | 0 | 2026-12-19 04:39:46 |
| qist/0821 | 🚫 黑名单 | - | `-` | 0 | 2026-09-20 06:58:54 |
| qist/0825 | 🚫 黑名单 | - | `-` | 0 | 2026-09-20 06:58:54 |
| qist/0826 | 🚫 黑名单 | - | `-` | 0 | 2026-09-20 06:58:54 |
| qist/0827 | 🚫 黑名单 | - | `-` | 0 | 2026-09-20 06:58:54 |
| qist/367 | 🚫 黑名单 | - | `-` | 0 | 2026-09-20 06:58:54 |
| qist/9918 | 🟢 可用 | 15266 | `29d8ae4cbdc8` | 0 | 2026-12-19 04:39:46 |
| qist/99188 | 🟢 可用 | 15244 | `d5f968228431` | 0 | 2026-12-19 04:39:46 |
| gao/js | 🚫 黑名单 | - | `-` | 0 | 2026-09-20 06:58:54 |
| gao/XYQ | 🟢 可用 | 19203 | `82db008c0fa4` | 0 | 2026-12-19 04:39:46 |
| gao/0821 | 🚫 黑名单 | - | `-` | 0 | 2026-09-20 06:58:54 |
| gao/0825 | 🚫 黑名单 | - | `-` | 0 | 2026-09-20 06:58:54 |
| gao/0826 | 🚫 黑名单 | - | `-` | 0 | 2026-09-20 06:58:54 |
| gao/0827 | 🟢 可用 | 9973 | `1c2b6b2f9aa0` | 0 | 2026-12-19 04:39:46 |
| cluntop/jsm | 🟢 可用 | 40250 | `01f78fa2f200` | 0 | 2026-12-19 04:39:46 |
| cluntop/box | 🟢 可用 | 29281 | `cde71190737b` | 0 | 2026-12-19 04:39:46 |
| cluntop/fun | 🟢 可用 | 34725 | `b64ba7faa095` | 0 | 2026-12-19 04:39:46 |
| cluntop/aa | 🟢 可用 | 16215 | `7c28549d4358` | 0 | 2026-12-19 04:39:46 |
| cluntop/bb | ⚫ 已停用 | - | `-` | 16 | 2026-10-29 05:16:14 |
| cluntop/wv | 🟢 可用 | 3406 | `3172c3f8a933` | 0 | 2026-12-19 04:39:46 |
| cluntop/test | 🟢 可用 | 1923 | `9f57a4a67587` | 0 | 2026-12-19 04:39:46 |
| nxppru/jsm | 🚫 黑名单 | - | `-` | 0 | 2026-09-20 06:58:54 |
| nxppru/js | 🚫 黑名单 | - | `-` | 0 | 2026-09-20 06:58:54 |
| nxppru/dianshi | 🚫 黑名单 | - | `-` | 0 | 2026-09-20 06:58:54 |
| nxppru/fty | 🚫 黑名单 | - | `-` | 0 | 2026-09-20 06:58:54 |
| nxppru/XYQ | 🟢 可用 | 19018 | `bce6b21e1c9b` | 0 | 2026-12-19 04:39:46 |
| nxppru/0821 | 🟢 可用 | 21010 | `8f15e6871a3a` | 0 | 2026-12-19 04:39:46 |
| nxppru/0825 | 🟢 可用 | 27092 | `44edcae15eff` | 0 | 2026-12-19 04:39:46 |
| nxppru/0826 | 🚫 黑名单 | - | `-` | 0 | 2026-09-20 06:58:54 |
| nxppru/0827 | 🚫 黑名单 | - | `-` | 0 | 2026-09-20 06:58:54 |
| top98 | 🟢 可用 | 16543 | `9e3411a57300` | 0 | 2026-12-19 04:39:46 |
| wex/newwex | 🟢 可用 | 33620 | `42f327f95ee5` | 0 | 2026-12-19 04:39:46 |
| pg/jsm | 🟢 可用 | 34366 | `aca21bfad0bf` | 0 | 2026-12-19 04:39:46 |
| fatcat/tv | 🚫 黑名单 | - | `-` | 0 | 2026-09-20 06:58:54 |
| liu673cn/m | 🚫 黑名单 | - | `-` | 0 | 2026-09-20 06:58:54 |
| deepseek/8815wmz | 🔴 失效 | 30527 | `bd4edab3407a` | 1 | 2026-12-18 06:42:04 |
| deepseek/gaoops404 | 🟢 可用 | 17470 | `d4ad2c88a3ba` | 0 | 2026-12-19 04:39:46 |
| deepseek/gao777520 | 🟢 可用 | 17470 | `d4ad2c88a3ba` | 0 | 2026-12-19 04:39:46 |
| tushen6/tvbox | 🔴 失效 | 8115 | `224249b4b2d2` | 2 | 2026-12-18 06:42:06 |
| victor/tvbox | 🟢 可用 | 49829 | `c979bbce4a30` | 0 | 2026-12-19 04:39:46 |
| franksun/cks2026 | 🟢 可用 | 23989 | `7a0fc8068beb` | 0 | 2026-12-19 04:39:46 |
| yingm/dm | 🟢 可用 | 8737 | `4cd6fd0b453b` | 0 | 2026-12-19 04:39:46 |
| bocai/x4pro | ⚫ 已停用 | - | `-` | 12 | 2026-11-13 06:25:06 |
| bocai/x4 | 🟢 可用 | 56438 | `6640c6cc3d61` | 0 | 2026-12-19 04:39:46 |
| bocai/update | ⚫ 已停用 | - | `-` | 4 | 2026-12-12 11:19:39 |
| xingfu/bbm | 🟢 可用 | 53722 | `8cd2c64de453` | 0 | 2026-12-19 04:39:46 |
| fantaiying/tv | 🔴 失效 | 18351 | `fe338649b018` | 1 | 2026-12-18 06:42:04 |
| aowu/kstore | 🟢 可用 | 15131 | `81704e1842bf` | 0 | 2026-12-19 04:39:46 |
| shaoer/tv | 🟢 可用 | 35203 | `a242c276c64b` | 0 | 2026-12-19 04:39:46 |
| laozhang/serv00 | 🟢 可用 | 12834 | `d4f3737adace` | 0 | 2026-12-19 04:39:46 |
| zhouj/box | 🟢 可用 | 5803 | `adb8c317552c` | 0 | 2026-12-19 04:39:42 |
| cainisi/tv | 🟢 可用 | 16013 | `727600c8f311` | 0 | 2026-12-19 04:39:42 |
| xiaxia/qk4k | 🟢 可用 | 22658 | `1e5cc37784ec` | 0 | 2026-12-19 04:39:46 |
| xiaokai/kai | 🟢 可用 | 20844 | `6507a05f0e5b` | 0 | 2026-12-19 04:39:46 |
| dongli/chigua | 🔴 失效 | 60026 | `af6ae9d0d52d` | 1 | 2026-12-18 06:42:05 |
| juwan/xhz | 🟢 可用 | 19728 | `7594130e1ba6` | 0 | 2026-12-19 04:39:42 |
| hajimi/kstore | 🟢 可用 | 57138 | `1584e19981bd` | 0 | 2026-12-19 04:39:42 |
| zhenliu/cccimg | 🟢 可用 | 33298 | `a6f843784086` | 0 | 2026-12-19 04:39:42 |
| xiaohuban/hb | 🔴 失效 | 105808 | `c526cd417175` | 1 | 2026-12-18 06:42:05 |
| tianshen/iy | 🔴 失效 | 95892 | `ed96329fd12d` | 1 | 2026-12-18 06:42:05 |
| xingwei/kstore | 🟢 可用 | 37385 | `1913caf07282` | 0 | 2026-12-19 04:39:46 |
| ysc/wangxiaoer-tvbox | 🟢 可用 | 33620 | `42f327f95ee5` | 0 | 2026-12-19 04:39:46 |
| sv/tiantian-qiaoji | 🟢 可用 | 41791 | `501fbca4734f` | 0 | 2026-12-19 04:39:46 |
| sv/api | 🟢 可用 | 61420 | `d55347b80fed` | 0 | 2026-12-19 04:39:46 |
| sv/feimao | 🟢 可用 | 23283 | `f7c9b666cf68` | 0 | 2026-12-19 04:39:46 |
| sv/wangxiaoer | 🟢 可用 | 27934 | `45c10db6b013` | 0 | 2026-12-19 04:39:46 |
| sv/xiaobudian | 🟢 可用 | 35955 | `024c480be071` | 0 | 2026-12-19 04:39:46 |
| sv/xiaomi | 🟢 可用 | 18269 | `d69559a1d7fe` | 0 | 2026-12-19 04:39:46 |
| sv/xiaosa | 🟢 可用 | 62428 | `6b42af294f86` | 0 | 2026-12-19 04:39:46 |
| sv/liucn-m | 🟢 可用 | 57874 | `784d1e374385` | 0 | 2026-12-19 04:39:46 |
| sv/changqing | 🟢 可用 | 24728 | `3a3fbd37936e` | 0 | 2026-12-19 04:39:46 |
| sv/iqinu | 🔴 失效 | 46286 | `4284d960a04a` | 1 | 2026-12-18 06:42:05 |
| sv/fenxiangzhe | 🟢 可用 | 83634 | `3d06706f4582` | 0 | 2026-12-19 04:39:46 |
| sv/lege-dj | 🟢 可用 | 40179 | `2c3010461fcb` | 0 | 2026-12-19 04:39:46 |
| sv/fongmi-z | 🟢 可用 | 18346 | `e2ce3bab3cbf` | 0 | 2026-12-19 04:39:46 |
| sv/xiaogege | 🟢 可用 | 6185 | `b3612dd5ed79` | 0 | 2026-12-19 04:39:46 |
| sv/tianwei | 🟢 可用 | 51249 | `ca637f0d2781` | 0 | 2026-12-19 04:39:46 |
| sv/tiantiankaixin | 🟢 可用 | 65316 | `c7915f8f26c0` | 0 | 2026-12-19 04:39:46 |
| sv/xiangyaqing | 🟢 可用 | 33882 | `df4c4da45d12` | 0 | 2026-12-19 04:39:46 |
| sv/baipiao | 🟢 可用 | 4633 | `66216c15de73` | 0 | 2026-12-19 04:39:46 |
| sv/xiquyinyue | 🟢 可用 | 13739 | `8ee9bb2639a4` | 0 | 2026-12-19 04:39:46 |
| shiguang/svip | 🟢 可用 | 108349 | `8832da306e2e` | 0 | 2026-12-19 04:39:46 |
| jinying/wdjyys | 🟢 可用 | 69634 | `b71483ed7603` | 0 | 2026-12-19 04:39:46 |
| lubin | 🟢 可用 | 3073 | `2483a17bb31c` | 0 | 2026-12-19 04:39:46 |
| ysc | 🟢 可用 | 3125 | `f08ea5f7e853` | 0 | 2026-12-19 04:39:46 |
| awesome-zhuiju-free | 🟢 可用 | 24051 | `4503a7976845` | 0 | 2026-12-19 04:39:46 |
| cluntop/yt | ⚫ 已停用 | - | `-` | 15 | - |
| feimao2/catvod | ⚫ 已停用 | - | `-` | 14 | 2026-09-25 10:09:09 |
| canary/moyu-direct | 🟢 可用 | 34071 | `6022c23ac195` | 0 | 2026-12-19 04:39:46 |
| sv/quanying | 🔴 失效 | - | `-` | 1 | 2026-12-18 06:42:06 |
| guovin-gd-ipv4 | 🟢 可用 | 106329 | `7b6f299f36c3` | 0 | 2026-12-19 04:39:46 |
| guovin-release | 🟢 可用 | 263085 | `30e78fb068be` | 0 | 2026-12-19 04:39:46 |
| 3377-iptv | 🟢 可用 | 566720 | `00ff6a5214cb` | 0 | 2026-12-19 04:39:46 |
| kshao123-tv | 🟢 可用 | 676104 | `96db46fe5804` | 0 | 2026-12-19 04:39:46 |
| bestfan-status | 🟢 可用 | 116559 | `9318ff2282a3` | 0 | 2026-12-19 04:39:46 |
| bruce0422-iptv | 🟢 可用 | 826024 | `f40c33c4bce1` | 0 | 2026-12-19 04:39:46 |
| juntv-main | 🟢 可用 | 360739 | `82ac177d6c93` | 0 | 2026-12-19 04:39:46 |
| zhi35-iptv | 🟢 可用 | 81310 | `6f3ebf86fa31` | 0 | 2026-12-19 04:39:46 |
| itcoffe-itv | 🟢 可用 | 180529 | `5eb364bf9dd7` | 0 | 2026-12-19 04:39:46 |
| xuy132-tv | ⚫ 已停用 | - | `-` | 10 | 2026-11-23 05:57:29 |
| svefnz-iptvn | 🟢 可用 | 72105 | `bbccdf6e3352` | 0 | 2026-12-19 04:39:46 |
| yoursmile66-tvbox | 🟢 可用 | 114941 | `642a23605a7a` | 0 | 2026-12-19 04:39:46 |
| ibert-fmml | 🟢 可用 | 26772 | `ff2ecd34f25e` | 0 | 2026-12-19 04:39:46 |
| ibert-ycl | 🟢 可用 | 35029 | `51ad8d105470` | 0 | 2026-12-19 04:39:46 |
| vbskycn-iptv4 | 🟢 可用 | 74430 | `3ebf50d5b847` | 0 | 2026-12-19 04:39:46 |
| yuechan-iptv | 🟢 可用 | 33681 | `0d381407e060` | 0 | 2026-12-19 04:39:46 |
| burningc4-iptv | 🟢 可用 | 8021 | `6a888a9258bd` | 0 | 2026-12-19 04:39:46 |
| hujingguang-cntv | 🟢 可用 | 14779 | `d8d21c11ab82` | 0 | 2026-12-19 04:39:46 |
| ccsh-iptv | 🟢 可用 | 1427519 | `8581df6a860d` | 0 | 2026-12-19 04:39:46 |
| kimwang-bbxx365lite | 🟢 可用 | 1162814 | `1b0c8c5df9c3` | 0 | 2026-12-19 04:39:46 |
| iptv0610-xp | ⚫ 已停用 | - | `-` | 10 | 2026-10-22 04:21:00 |
| fanmingming-index | 🟢 可用 | 28517 | `76cf22fd7d77` | 0 | 2026-12-19 04:39:46 |
| yang-gather | 🟢 可用 | 26227 | `f945658ede25` | 0 | 2026-12-19 04:39:46 |
| xisohi-china-iptv | 🟢 可用 | 131447 | `50021af4b2fb` | 0 | 2026-12-19 04:39:53 |
| kilvn-iptv | 🔴 失效 | - | `-` | 15 | - |
| iill-gather | 🔴 失效 | - | `-` | 15 | - |
| zbds-iptv4 | 🟡 降级 | 6990 | `a90ac74d98e3` | 15 | - |
| zwc456baby-iptv | 🟡 降级 | 300 | `06c973801cce` | 15 | - |
| yang-migu | 🟡 降级 | 13173 | `5af92f6651f4` | 15 | - |
| romaxa55-cn | 🟢 可用 | 6967 | `0a07f49fa849` | 0 | 2026-12-19 04:39:53 |
| qist/duanju | ⚫ 已停用 | - | `-` | 15 | - |
| qist/duoduo | ⚫ 已停用 | - | `-` | 15 | - |
| qist/wogg | ⚫ 已停用 | - | `-` | 15 | - |
| gao/duanju | ⚫ 已停用 | - | `-` | 15 | - |
| nxppru/duanju | ⚫ 已停用 | - | `-` | 15 | - |
| cluntop/duanju | ⚫ 已停用 | - | `-` | 15 | - |
<!-- availability:end -->
