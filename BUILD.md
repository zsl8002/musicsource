# 自动化验源与构建说明

## 自动流程

`scripts/audit.py` 从 `discovery/lx-hub-repositories.json` 读取候选仓库，查询 GitHub 仓库元数据和递归文件树，发现 JavaScript 文件并做只读静态检查：

- 每个仓库最多检查 20 个 JS 文件；单文件上限 256 KiB。
- 记录仓库许可证 SPDX ID、默认分支、文件路径、SHA-256。
- 检查危险进程调用、文件系统访问、动态执行和疑似硬编码凭据。
- 使用 `node --check` 做语法检查。
- 输出 `dist/source-audit-report.json` 和 `dist/source-audit-report.md`。

**安全边界：任何候选 JS 都不会被执行，也不会自动复制到 `sources/`。** “eligible_for_manual_review”只代表静态检查没有命中规则且许可证处于初筛白名单，不代表代码安全、可播放或许可结论已经完成。

## 构建发布

`python3 scripts/audit.py` 先生成验源报告；`python3 scripts/build.py` 再对人工批准的 `sources/*.js` 执行静态扫描和 Node 语法检查，生成：

- `dist/songloft-lx-sources.zip`
- `dist/manifest.json`
- `dist/SHA256SUMS`
- `dist/source-audit-report.json`
- `dist/source-audit-report.md`

ZIP 内含当前已批准音源、manifest 和候选仓库审计报告。候选代码不会被自动打包。

GitHub Actions 在 main 推送、每周一 UTC 03:23、手动触发或 v* 标签触发时运行；成功后发布 GitHub Release。

## 当前限制与下一阶段

此版本实现仓库发现、许可证初筛、静态安全审计和语法检查。它**尚未执行 LX 音源接口**，因此没有搜索、详情、音频 URL 或真实播放成功率数据。下一阶段需要在无宿主权限、资源受限且网络出口受控的隔离运行环境中，针对 LX Music 约定的接口实现适配测试；不能直接在普通 CI runner 中执行不可信脚本。
