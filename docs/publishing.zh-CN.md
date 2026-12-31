# 发布仓库与静态网站

[English](publishing.md)

此仓库的根目录就是静态站点。`index.html`、`index.zh-CN.html`、`docs/`、`web/` 和 `skills/` 必须保持相对位置。网页依赖的图片、数据和示例都在仓库里。`docs/` 只放说明文件。

## 发布前

建议仓库名为 `track-day-real-to-sim`，默认分支为 `main`。只把本目录中的审核文件提交到新仓库。解压 ZIP 后进入最外层的 `track-day-real-to-sim` 文件夹，在这里创建仓库。不要从它的上级工作区直接提交。

```sh
python3 tools/release.py
python3 -B -m unittest discover -s tests -v
python3 tools/install.py --dest ../preview-skills
```

第三条仅预览复制计划。确认 [NOTICE](../NOTICE.zh-CN.md) 与三份子手册署名均保留。若分发者增加图、视频或第三方示例，逐个核对授权和隐私。GitHub 上的源文件和 Pages 页面都可能公开可见。

## 建立仓库

本地目录不含 Git 历史。确认当前路径为项目根目录，且预备发布的 GitHub 新仓库为空。以下命令将清单中的文件加入一个新仓库，保留隐藏文件。先核对 `git status`，再自行提交与推送。已有仓库请使用自己的分支与合并流程。

```sh
git init -b main
python3 -c "import pathlib,subprocess; p=pathlib.Path('MANIFEST.sha256'); subprocess.run(['git','add','--',p.name]+[s.split('  ',1)[1] for s in p.read_text().splitlines()],check=True)"
git status --short
git diff --cached --stat
```

站点默认识别标准项目地址 `https://用户名.github.io/仓库名/`，头部显示仓库链接，快速开始区提供源码下载。若发布分支不叫 `main`，同步修改根目录 `index.html` 和 `index.zh-CN.html` 的 `meta[name=source-branch]`，再按[维护说明](../CONTRIBUTING.zh-CN.md)更新清单。自定义域名和本地文件使用安装入口，不猜测远端地址。

## 发布 GitHub Pages

在仓库的 **Settings → Pages**，将 **Build and deployment** 下的 **Source** 设为 **Deploy from a branch**，选择默认分支和 **/(root)**，保存。根目录已有 `.nojekyll`。操作细节见 [GitHub 官方 Pages 设置](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site)。

发布后从 Pages 给出的地址打开首页，确认镜头图集、同帧机位切换、照片滑杆、两段 7 秒同步回放的播放和逐帧定位、三套手册、短片和练习下载都能访问。若出现资源 404，先查发布源是否选为根目录，以及有没有多套一层外部文件夹。

## 发布可校验的 ZIP

在干净副本里构建。下面命令拒绝覆盖已有 ZIP 和同名校验文件。

```sh
python3 tools/release.py --zip ../track-day-real-to-sim.zip
```

将生成的 ZIP 与 `track-day-real-to-sim.zip.sha256` 放在同一目录。macOS 可在该目录运行 `shasum -a 256 -c track-day-real-to-sim.zip.sha256`，Linux 可运行 `sha256sum -c track-day-real-to-sim.zip.sha256`。Windows 可用 `Get-FileHash .\track-day-real-to-sim.zip -Algorithm SHA256` 对比文本摘要。

如需按字节校验，请把这两个文件作为同一版本的 Release 附件分发。GitHub 自动生成的分支或标签快照可能采用不同压缩方式与根文件夹名，适合解压后运行 `python3 tools/release.py` 验证清单。参见 [GitHub 源码归档说明](https://docs.github.com/en/repositories/working-with-files/using-files/downloading-source-code-archives)。摘要用于检查文件一致性。下载者还需要确认发布者和来源。
