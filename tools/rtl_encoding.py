#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""RTL 源码编码检查 / 修复小工具（工作区应为 GBK 无 BOM）。

编码策略（两份编码，各司其职）：
  * 工作区（本地磁盘）：GBK / CP936 / 无 BOM
      Quartus 的文本编辑器和 ModelSim 的编辑器都只按 Windows ANSI 解码，
      工作区放 UTF-8 时这两个工具里中文注释全是乱码。
  * 仓库（Git）：UTF-8
      由 .gitattributes 里的 working-tree-encoding=GBK 自动转换，
      所以 GitHub 网页、Linux/macOS、别人的电脑上看到的都是正常的 UTF-8。
  * 绝对不要加 BOM：ModelSim 10.6e 的 vlog 会报
    "vlog-13067 Syntax error, unexpected non-printable character 0xef"，编译失败。

用法：
  python tools/rtl_encoding.py check    # 检查工作区文件是否为 GBK 无 BOM
  python tools/rtl_encoding.py fix      # 把工作区文件统一转成 GBK 无 BOM

注意：fix 之后工作区内容会变，但 git 会因为 working-tree-encoding 认为内容未变
（仓库里仍是同样的 UTF-8），不需要额外提交编码改动。
"""

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TARGETS = ["exp3/rtl", "exp3/tb", "exp3/cpld", "exp3/sim"]
EXTS = (".v", ".sv", ".vh", ".svh", ".qsf", ".sdc", ".do")
BOM = b"\xef\xbb\xbf"


def iter_files():
    for rel in TARGETS:
        base = os.path.join(ROOT, rel)
        if not os.path.isdir(base):
            continue
        for name in sorted(os.listdir(base)):
            if name.lower().endswith(EXTS):
                yield os.path.join(base, name)


def detect(raw):
    """返回 (编码名, 是否合规)。合规 = GBK 无 BOM（纯 ASCII 也算合规）。"""
    if raw[:3] == BOM:
        return "utf-8-bom", False
    if all(b < 128 for b in raw):
        return "ascii", True          # 纯 ASCII 在 GBK/UTF-8 下都一样
    try:
        raw.decode("utf-8")
        return "utf-8", False         # 能按 UTF-8 解出来 -> 工作区存错了
    except UnicodeDecodeError:
        pass
    try:
        raw.decode("gbk")
        return "gbk", True
    except UnicodeDecodeError:
        return "unknown", False


def cmd_check():
    bad = 0
    files = list(iter_files())
    for path in files:
        enc, ok = detect(open(path, "rb").read())
        if not ok:
            bad += 1
        print("%s %-40s %s" % ("OK " if ok else "!! ", os.path.relpath(path, ROOT), enc))
    print("\n共 %d 个文件，%d 个不合规（工作区应为 GBK 无 BOM）" % (len(files), bad))
    if bad:
        print("执行 `python tools/rtl_encoding.py fix` 可一键修正。")
    return 0 if bad == 0 else 1


def cmd_fix():
    for path in iter_files():
        raw = open(path, "rb").read()
        enc, ok = detect(raw)
        if ok:
            print("skip %-40s %s" % (os.path.relpath(path, ROOT), enc))
            continue
        if raw[:3] == BOM:
            text = raw[3:].decode("utf-8")
        elif enc == "utf-8":
            text = raw.decode("utf-8")
        else:
            print("!!   %-40s 无法识别编码，请手工处理" % os.path.relpath(path, ROOT))
            continue
        try:
            data = text.encode("gbk")
        except UnicodeEncodeError as e:
            print("!!   %-40s 含 GBK 表示不了的字符：%s" % (os.path.relpath(path, ROOT), e))
            continue
        open(path, "wb").write(data)
        print("done %-40s %s -> gbk" % (os.path.relpath(path, ROOT), enc))
    return 0


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in ("check", "fix"):
        print(__doc__)
        return 2
    return cmd_check() if sys.argv[1] == "check" else cmd_fix()


if __name__ == "__main__":
    sys.exit(main())
