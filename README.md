# typeset-academic-pdf

在任意仓库里用 [uv](https://docs.astral.sh/uv/guides/tools/) 和 Tectonic 排版中文或双语论文。最小项目只有 `paper.tex` 和 `paper.pdf`。模板、字体和编译中间文件都在项目目录外。

## 从 GitHub 直接运行

在稿件仓库里运行以下命令。已有稿件请跳过带 `--init` 的一行。

```sh
TOOL='git+https://github.com/iamwrm/typeset-academic-pdf.git@v0.1.0'
uvx --from "$TOOL" academic-pdf --init paper.tex
# 编辑 paper.tex 后重新编译
uvx --from "$TOOL" academic-pdf paper.tex
```

`--init` 创建一份可编辑的示例并编译，遇到同名源文件会退出。编译成功后才替换 PDF。用 `-o reports/final.pdf` 指定输出路径。需要固定到某次提交时，把 `@v0.1.0` 换成 `@` 加完整提交哈希。

经常使用时，可以在机器上安装一次，之后在任意目录调用。

```sh
uv tool install 'git+https://github.com/iamwrm/typeset-academic-pdf.git@v0.1.0'
academic-pdf paper.tex
```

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
# dependencies = ["typeset-academic-pdf @ git+https://github.com/iamwrm/typeset-academic-pdf.git@v0.1.0"]
# ///
import sys
from typeset_academic_pdf import build_pdf

pdf = build_pdf(sys.argv[1])
print(pdf)
```

`build_pdf(source, output=None, *, include=())` 返回生成的 PDF 路径。可以使用 `init_source("paper.tex")` 单独生成初稿。

## 依赖和缓存

项目只通过 GitHub 分发，包元数据使用 [防止误传 PyPI 的标记](https://packaging.python.org/en/latest/guides/writing-pyproject-toml/#classifiers)。uv 从 PyPI 安装构建工具和 [tecto 0.17.0](https://pypi.org/project/tecto/0.17.0/)，该依赖封装了 Tectonic 的可执行文件。首次使用需要网络下载 TeX 资源。模板内置字体子集，遇到缺失的中文字符时会从 [Noto CJK](https://github.com/notofonts/noto-cjk/tree/9b0f1436e455d902de067a2501422e5dc71ad16b/Serif) 下载常规与粗体字库，校验 SHA-256 后缓存并重试。两份字库共约 47 MiB。Linux ARM64 的静态引擎还需要 [ICU 71 断行数据](https://github.com/unicode-org/icu/releases/tag/release-71-1)，工具会自动获取并校验，已有 `ICU_DATA` 设置时会沿用。稿件在本机编译。

字体和断行数据缓存在 `$XDG_CACHE_HOME/typeset-academic-pdf`。未设置时，macOS 使用 `~/Library/Caches/typeset-academic-pdf`，Linux 使用 `~/.cache/typeset-academic-pdf`。

## 完整项目和测试

需要可编辑的模板、源码目录或修订对照稿时，参阅 [构建说明](references/build.md) 和 [修订流程](references/revisions.md)。三篇示例和修订稿的回归测试使用同一份 [公共模板](assets/template/)。在本仓库根目录可运行以下测试。

```sh
uv run --no-project --with-editable . python -m unittest discover -s tests
uv run --no-project --with-editable . --with PyMuPDF==1.26.6 python scripts/verify_tectonic.py --strict-pixels
```
