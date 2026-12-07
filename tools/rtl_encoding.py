#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""RTL 源码编码自检 / 修正小工具。

编码约定（仓库和工作区完全一样，git 不做转码）：
  * .v / .do / .qsf / .sdc  ->  GBK(CP936)，无 BOM
      ModelSim 10.6e 和 Quartus 17.1 的编辑器只按 Windows ANSI 解码，
      UTF-8 的中文注释在这两个软件里会显示成乱码。
  * .md / .txt              ->  UTF-8，GitHub 网页要能正常显示。
  * 绝对不要加 BOM：ModelSim 的 vlog 会把 BOM 当非法字符，
    报 "vlog-13067 ... non-printable character 0xef"，编译失败。

用法：
  python tools/rtl_encoding.py check    # 检查上述源码文件是否 GBK 无 BOM
  python tools/rtl_encoding.py fix      # 把 UTF-8/BOM 的文件转成 GBK 无 BOM（转完要提交）
"""

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXTS = (".v", ".sv", ".vh", ".svh", ".qsf", ".sdc", ".do")
SKIP_DIRS = {".git", ".workbuddy", "资料", "work", "db", "incremental_db",
             "output_files", "greybox_tmp", "Objects", "Listings"}
BOM = b"\xef\xbb\xbf"


def iter_files():
    for root, dirs, names in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for name in sorted(names):
            if name.lower().endswith(EXTS):
                yield os.path.join(root, name)


def detect(raw):
    """返回 (编码名, 是否合规)。合规 = GBK 无 BOM（纯 ASCII 也算合规）。"""
    if raw[:3] == BOM:
        return "utf-8-bom", False
    if all(b < 128 for b in raw):
        return "ascii", True
    try:
        raw.decode("utf-8")
        return "utf-8", False          # 能按 UTF-8 解出来 -> 这两个软件里会乱码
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
        print("%s %-52s %s" % ("OK " if ok else "!! ", os.path.relpath(path, ROOT), enc))
    print("\n共 %d 个文件，%d 个不合规（应为 GBK 无 BOM）" % (len(files), bad))
    if bad:
        print("执行 `python tools/rtl_encoding.py fix` 可一键修正，修完记得提交。")
    return 0 if bad == 0 else 1


def cmd_fix():
    for path in iter_files():
        raw = open(path, "rb").read()
        enc, ok = detect(raw)
        if ok:
            print("skip %-52s %s" % (os.path.relpath(path, ROOT), enc))
            continue
        if raw[:3] == BOM:
            text = raw[3:].decode("utf-8")
        elif enc == "utf-8":
            text = raw.decode("utf-8")
        else:
            print("!!   %-52s 无法识别编码，请手工处理" % os.path.relpath(path, ROOT))
            continue
        try:
            data = text.encode("gbk")
        except UnicodeEncodeError as e:
            print("!!   %-52s 含 GBK 表示不了的字符：%s" % (os.path.relpath(path, ROOT), e))
            continue
        open(path, "wb").write(data)
        print("done %-52s %s -> gbk" % (os.path.relpath(path, ROOT), enc))
    return 0


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in ("check", "fix"):
        print(__doc__)
        return 2
    return cmd_check() if sys.argv[1] == "check" else cmd_fix()


if __name__ == "__main__":
    sys.exit(main())
