# Publishing the repository and static site

[简体中文](publishing.zh-CN.md)

The repository root is the static site. Preserve the relative locations of `index.html`, its Chinese sibling, `web/`, `docs/` and `skills/`. The site reads bundled images, data and examples. The `docs/` folder holds documentation only.

## Before publishing

The suggested repository name is `track-day-real-to-sim` and default branch is `main`. Commit only reviewed files in this folder. After extracting the release ZIP, enter the outer `track-day-real-to-sim` directory and initialize the repository there. Keep the parent workspace separate.

```sh
python3 tools/release.py
python3 -B -m unittest discover -s tests -v
python3 tools/install.py --dest ../preview-skills
```

The third command only previews the installation. Preserve the [NOTICE](../NOTICE.md) and all three handbooks’ credits. Check rights and privacy for any additional images, videos or third-party examples. Both GitHub source files and Pages output may be publicly visible.

## Create a repository

The release ZIP contains no Git history. Confirm you are at the project root and the target GitHub repository is empty. These commands stage the manifest and its files, including dotfiles, in a new repository. Review `git status` before committing and pushing. For existing repositories, follow your normal branch and merge process.

```sh
git init -b main
python3 -c "import pathlib,subprocess; p=pathlib.Path('MANIFEST.sha256'); subprocess.run(['git','add','--',p.name]+[s.split('  ',1)[1] for s in p.read_text().splitlines()],check=True)"
git status --short
git diff --cached --stat
```

The site recognizes standard project addresses such as `https://username.github.io/repository/`. It then adds a repository link to the header and a source download to Quick start. For a branch other than `main`, update `meta[name=source-branch]` in both home pages, starting with `index.html`, and refresh the manifest following the [contributor guide](../CONTRIBUTING.md). Custom domains and local files show the installation link without guessing a remote URL.

## Publish with GitHub Pages

In **Settings → Pages**, under **Build and deployment**, set **Source** to **Deploy from a branch**. Choose the default branch and **/(root)** and save. The root already contains `.nojekyll`. See the [GitHub Pages configuration guide](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site).

Open the published address and check the gallery, same-frame angle changes, comparison sliders, playback and frame stepping for both seven-second clips, all three handbooks, language switches and practice downloads. For missing assets, check that the source points to the root and that no extra enclosing directory was added.

## Publish a verifiable ZIP

Build in a clean copy. The command refuses to overwrite an existing ZIP or checksum.

```sh
python3 tools/release.py --zip ../track-day-real-to-sim.zip
```

Keep the generated ZIP and `track-day-real-to-sim.zip.sha256` together. In that directory, use `shasum -a 256 -c track-day-real-to-sim.zip.sha256` on macOS or `sha256sum -c track-day-real-to-sim.zip.sha256` on Linux. On Windows, compare `Get-FileHash .\track-day-real-to-sim.zip -Algorithm SHA256` with the text digest.

For a byte-for-byte check, distribute both as attachments to the same release. GitHub branch and tag archives may use different compression and root directory names. Extract those archives and run `python3 tools/release.py` to verify the manifest. See [GitHub source archives](https://docs.github.com/en/repositories/working-with-files/using-files/downloading-source-code-archives). A digest checks consistency. Downloaders should also confirm the publisher and source.
