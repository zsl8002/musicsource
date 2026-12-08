# 参考项目与音源发现清单

## 1. lx-hub：音源发现与实测流程参考

- 项目：https://github.com/zlyon/lx-hub
- README：https://github.com/zlyon/lx-hub#readme
- 在线演示：https://zlyon.github.io/lx-hub/
- 当前检查版本：main，仓库页面标示 v1.3.0
- 许可：CC BY-NC-ND 4.0（署名-非商业性使用-禁止演绎）

### 可借鉴的产品思路（自行实现，不复制其代码）

1. 从公开 GitHub 仓库发现洛雪 JS 音源。
2. 提取音源名称、版本、作者、支持平台等元数据。
3. 将不可信音源放入隔离环境进行加载测试。
4. 分平台测试搜索、歌曲详情和真实音频 URL，而不只检查脚本是否声明支持某平台。
5. 记录检测时间、成功平台、失败原因和脚本 SHA-256。
6. 定时重新检测；只将通过安全检查且至少一个平台实测成功的音源纳入推荐导出包。
7. 导出兼容 LX 音源管理器的 JS 文件及 ZIP 清单。

### 安全设计参考

- 对脚本运行设置独立进程、资源限制和硬超时。
- 网络请求必须防 SSRF：拒绝环回、私网、链路本地、云元数据地址；逐跳检查重定向目标。
- 默认不开放文件系统、子进程、环境变量、任意模块加载等宿主能力。
- 静态危险特征扫描只能作为第一道筛查，不能替代隔离运行。
- 沙箱测试也不代表脚本绝对安全；导出前仍需人工审查。

### 许可边界

本仓库仅记录该项目作为设计参考，不复制、改写或重新分发 lx-hub 的源码、界面、资源或其衍生代码。若未来需要复用其代码，必须先取得许可方明确授权，并重新核对许可条款。

## 2. lx-hub 内置公开仓库清单（仅作为候选发现入口）

以下仓库来自 lx-hub 的 `builtin-repos.json`。它们只是待审计的发现入口，不代表其中每个脚本安全、有效或获得 Songloft/LX Music 兼容认证。

- https://github.com/guoyue2010/lxmusic-
- https://github.com/LXJ-George666/LXMusic-Yinyuan
- https://github.com/Macrohard0001/lx-ikun-music-sources
- https://github.com/NeoDtime/lxmusic-source3
- https://github.com/haonanren118/jiexiang-Music-Source
- https://github.com/pronii/lx-music-qdy-mini
- https://github.com/wzh15802/lxmusic
- https://github.com/ShaneLee-9/lx-music-source-merge
- https://github.com/kayee0212/lx-music-yinyuan
- https://github.com/luanmuc/lx-music-source
- https://github.com/Lingeng27/lx-music-1010-source
- https://github.com/shiliu6924/lx-music-source
- https://github.com/fengs2021/lx-music-merged-source

### 收录规则

- 先获取仓库源码和许可证信息，再审计具体 JS 文件。
- 不自动执行发现到的脚本。
- 不收录含个人 Cookie、私有 Token、硬编码密钥或可疑宿主执行能力的脚本。
- 每个候选文件独立记录原始仓库、路径、提交版本、SHA-256 和审计状态。
- 只有完成静态检查、隔离实测和 Songloft 导入验证后，才进入正式发布包。
