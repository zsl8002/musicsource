# 构建说明

`python3 scripts/build.py` 会对 `sources/*.js` 执行静态危险特征检查与 Node.js 语法检查，再生成 `dist/songloft-lx-sources.zip`、`manifest.json` 和 `SHA256SUMS`。

音源脚本只做静态检查，不会在 CI 中运行。不要把个人密钥、Cookie 或私人 API 凭据提交到仓库。
