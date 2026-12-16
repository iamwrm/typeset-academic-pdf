# academic-pdf

在任意仓库里用 [uv](https://docs.astral.sh/uv/guides/tools/) 和 Tectonic 排版中文或双语论文。最小项目只有 `paper.tex` 和 `paper.pdf`。模板、字体和编译中间文件都在项目目录外。

## 给 Agent 的 Prompt

把这段提示词发给稿件仓库里的 Agent。新建稿件时附上正文，已有稿件则把 `paper.tex` 和 `paper.pdf` 换成实际文件名。

```text
请用 GitHub 上的 iamwrm/academic-pdf 和 Tectonic 把我的稿件排版成 paper.pdf。

如果已有 paper.tex，请保留原文，只按我的要求修改。否则用我提供的内容新建 paper.tex。
使用 article 文档类，在导言区写入 \input{layout}。把正文、公式、图表和参考文献
都写在这一个 .tex 文件里。模板和字体由工具提供。

在稿件目录用 uvx 直接从 GitHub 调用固定版本的编译工具。

uvx --from 'git+https://github.com/iamwrm/academic-pdf.git@v0.2.0' academic-pdf paper.tex

本次只允许新增或修改 paper.tex 和 paper.pdf。不要把模板、字体、脚本、虚拟环境
或编译中间文件留在仓库里。保留其他已有文件和改动。
完成后请确认 PDF 能正常打开，检查仓库里没有本次生成的其他文件，并告诉我两个文件的路径。
```

## 从 GitHub 直接运行

在稿件仓库里运行以下命令。已有稿件请跳过带 `--init` 的一行。

```sh
TOOL='git+https://github.com/iamwrm/academic-pdf.git@v0.2.0'
uvx --from "$TOOL" academic-pdf --init paper.tex
# 编辑 paper.tex 后重新编译
uvx --from "$TOOL" academic-pdf paper.tex
```

`--init` 创建一份可编辑的示例并编译，遇到同名源文件会退出。编译成功后才替换 PDF。用 `-o reports/final.pdf` 指定输出路径。需要固定到某次提交时，把 `@v0.2.0` 换成 `@` 加完整提交哈希。

经常使用时，可以在机器上安装一次，之后在任意目录调用。

```sh
uv tool install 'git+https://github.com/iamwrm/academic-pdf.git@v0.2.0'
academic-pdf paper.tex
```

### 从 v0.1.x 升级

只用 `uvx` 时，把 Git 标签更新为 `@v0.2.0` 即可。若曾用 `uv tool install` 安装旧版，请先运行 `uv tool uninstall typeset-academic-pdf`，再执行上面的安装命令。

Python 脚本需要同时更新依赖名和导入名。将依赖名改为 `academic-pdf`，把 `from typeset_academic_pdf import build_pdf` 改为 `from academic_pdf import build_pdf`。旧脚本可以继续固定在原标签。新版使用独立的缓存目录，首次使用时会按需重新下载字体和断行数据。

## 稿件格式

使用完整的 LaTeX 文档。要使用本仓库的版式和中文字体，在导言区写入 `\input{layout}`。

```tex
\documentclass[11pt,a4paper]{article}
\input{layout}
\begin{document}
\section{研究问题}
两次测量的平均值是 $m=(2+6)/2=4$。
\end{document}
```

工具只暂存主文件和明确指定的附加文件。多文件稿件可以重复传入 `--include`，路径相对主文件所在目录。只编译可信的源文件。

```sh
academic-pdf paper.tex --include sections/method.tex --include figures/plot.pdf
```

## Python 调用

在已有的 uv 脚本中可使用 [内联依赖声明](https://docs.astral.sh/uv/guides/scripts/)。保存为任意项目外的脚本，运行 `uv run /path/to/build_paper.py paper.tex`。

```python
# /// script
# requires-python = ">=3.9"
# dependencies = ["academic-pdf @ git+https://github.com/iamwrm/academic-pdf.git@v0.2.0"]
# ///
import sys
from academic_pdf import build_pdf

pdf = build_pdf(sys.argv[1])
print(pdf)
```

`build_pdf(source, output=None, *, include=())` 返回生成的 PDF 路径。可以使用 `init_source("paper.tex")` 单独生成初稿。

## 依赖和缓存

项目只通过 GitHub 分发，包元数据使用 [防止误传 PyPI 的标记](https://packaging.python.org/en/latest/guides/writing-pyproject-toml/#classifiers)。uv 从 PyPI 安装构建工具和 [tecto 0.17.0](https://pypi.org/project/tecto/0.17.0/)，该依赖封装了 Tectonic 的可执行文件。首次使用需要网络下载 TeX 资源。模板内置字体子集，遇到缺失的中文字符时会从 [Noto CJK](https://github.com/notofonts/noto-cjk/tree/9b0f1436e455d902de067a2501422e5dc71ad16b/Serif) 下载常规与粗体字库，校验 SHA-256 后缓存并重试。两份字库共约 47 MiB。Linux ARM64 的静态引擎还需要 [ICU 71 断行数据](https://github.com/unicode-org/icu/releases/tag/release-71-1)，工具会自动获取并校验，已有 `ICU_DATA` 设置时会沿用。稿件在本机编译。

字体和断行数据缓存在 `$XDG_CACHE_HOME/academic-pdf`。未设置时，macOS 使用 `~/Library/Caches/academic-pdf`，Linux 使用 `~/.cache/academic-pdf`。

## 完整项目和测试

需要可编辑的模板、源码目录或修订对照稿时，参阅 [构建说明](references/build.md) 和 [修订流程](references/revisions.md)。[三篇示例](examples/)和修订稿的回归测试使用同一份 [公共模板](template/)。在本仓库根目录可运行以下测试。

```sh
uv run --no-project --with-editable . python -m unittest discover -s tests
uv run --no-project --with-editable . --with PyMuPDF==1.26.6 python scripts/verify_tectonic.py --strict-pixels
```
