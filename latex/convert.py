#!/usr/bin/env python3
"""把 raw/ 下的书稿转换为 LaTeX 章节文件。

用法：python3 latex/convert.py
产物写入 latex/chapters/，不修改 raw/。
"""
import pathlib
import re
import subprocess

ROOT = pathlib.Path(__file__).resolve().parent
RAW = ROOT.parent / "raw"
OUT = ROOT / "chapters"

FILES = [
    ("前言.md", "00-preface.tex", "preface"),
    ("第0章 在开始之前.md", "01-chapter0.tex", "chapter"),
    ("第1章 程序由谁执行.md", "02-chapter1.tex", "chapter"),
    ("第2章 程序是怎么被运行的.md", "03-chapter2.tex", "chapter"),
    ("第3章 程序是怎么排布的.md", "04-chapter3.tex", "chapter"),
    ("第4章 程序是怎么连接的.md", "05-chapter4.tex", "chapter"),
    ("第5章 安全的思考.md", "06-chapter5.tex", "chapter"),
    ("后记.md", "07-epilogue.tex", "epilogue"),
    ("附录C：名词清单.md", "08-appendix.tex", "appendix"),
]


def preprocess(text: str) -> str:
    # 标题层级提升：章为 #，节为 ###，子节为 ####
    text = re.sub(r"^#### ", "### ", text, flags=re.M)
    text = re.sub(r"^### ", "## ", text, flags=re.M)
    # 图片：清空 alt（排版中不需要图注），SVG 换成转好的 PDF
    text = re.sub(r"!\[.*?\]\(chapter", "![](chapter", text)
    text = re.sub(
        r"\]\((chapter\d/[^)]*?-light\.svg)\)",
        lambda m: f"](assets/{pathlib.Path(m.group(1)).stem}.pdf)",
        text,
    )
    # 章标题里的制表符规范成空格
    text = re.sub(r"^(# .*?)\t", r"\1 ", text, flags=re.M)
    # 公式块与紧随的引用块之间补空行，否则 ">" 会被当成普通字符
    text = re.sub(r"(?m)^\$\$[ \t]*\n(>\s)", r"$$\n\n\1", text)
    return text


def heading_block(level: str, title: str) -> str:
    # 中文间的空格会被 xeCJK 吞掉，改用不折行空格保留
    title = title.replace(" ", "~")
    return (
        "\\phantomsection\n"
        f"\\{level}*{{{title}}}\n"
        f"\\addcontentsline{{toc}}{{{level}}}{{{title}}}"
    )


def postprocess(tex: str, kind: str) -> str:
    # 第一个章标题：去掉自动编号，忠实保留原文标题
    m = re.search(r"^\\chapter\{(.+?)\}\\label\{[^}]*\}\s*$", tex, flags=re.M)
    if m:
        title = m.group(1).replace(" ", "~")
        if kind == "appendix":
            block = (
                "\\phantomsection\n"
                "\\chapter*{附录}\n"
                "\\addcontentsline{toc}{chapter}{附录}\n"
                "\\markboth{附录}{附录}\n"
                "\\begin{center}\n{\\Large 名词清单}\n\\end{center}\n\\par"
            )
        else:
            block = (
                "\\phantomsection\n"
                f"\\chapter*{{{title}}}\n"
                f"\\addcontentsline{{toc}}{{chapter}}{{{title}}}\n"
                f"\\markboth{{{title}}}{{{title}}}"
            )
        tex = tex[: m.start()] + block + tex[m.end() :]

    # 节、子节同样不编号
    tex = re.sub(
        r"\\section\{(.+?)\}\\label\{[^}]*\}",
        lambda m: heading_block("section", m.group(1)),
        tex,
    )
    tex = re.sub(
        r"\\subsection\{(.+?)\}\\label\{[^}]*\}",
        lambda m: heading_block("subsection", m.group(1)),
        tex,
    )

    # 附录不保留开头的编写说明
    if kind == "appendix":
        tex = tex.replace(
            "本附录按术语在全书首次出现的顺序排列，解释以正文中的定义为主，必要时依据上下文归纳。",
            "",
        )

    # 所有图片统一独立成段并居中
    tex = re.sub(
        r"(\s*)\\pandocbounded\{\\includegraphics(\[[^\]]*\])?\{([^}]*)\}\}",
        lambda m: (
            "\\par\n"
            f"{m.group(1)}\\begin{{center}}\n"
            f"{m.group(1)}\\includegraphics{m.group(2) or ''}{{{m.group(3)}}}\n"
            f"{m.group(1)}\\end{{center}}\n"
            f"{m.group(1)}\\par"
        ),
        tex,
    )

    return tex


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for src_name, dst_name, kind in FILES:
        src = preprocess((RAW / src_name).read_text())
        tmp = OUT / ".tmp.md"
        tmp.write_text(src)

        proc = subprocess.run(
            [
                "pandoc",
                str(tmp),
                "-f",
                "markdown-implicit_figures",
                "-t",
                "latex",
                "--top-level-division=chapter",
                "--listings",
                "--wrap=none",
                "--columns=100",
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        tex = postprocess(proc.stdout, kind)
        (OUT / dst_name).write_text(tex)
        print(f"{src_name} -> chapters/{dst_name}")

    tmp = OUT / ".tmp.md"
    if tmp.exists():
        tmp.unlink()


if __name__ == "__main__":
    main()
