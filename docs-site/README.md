# 自动驾驶笔记网页版

在仓库根目录执行：

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r docs-site/requirements.txt
.venv/bin/python docs-site/build.py
.venv/bin/python -m http.server 8765 --bind 127.0.0.1 --directory docs-site/site
```

浏览器打开 http://127.0.0.1:8765/。网页由 Git 跟踪的章节笔记及图片生成。更新笔记后重新构建即可。

要发布到自己有管理权限的 GitHub 仓库，推送这份配置后，在 **Settings → Pages → Source** 选择 **GitHub Actions**，再到 **Actions** 运行 **Publish notes website**。部署成功后，该工作流会显示网址。
