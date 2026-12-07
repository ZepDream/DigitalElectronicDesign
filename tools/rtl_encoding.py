#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""源码编码自检 / 修正小工具。

编码约定：全部 UTF-8，无 BOM（仓库和工作区一致，git 不转码）。

为什么是 UTF-8（本机实测，2026-12-07）：
  * Quartus 17.1 的编辑器按 UTF-8 解码，GBK 文件在里面显示成方框。
  * ModelSim SE-64 10.6e 启动时 Tcl 编码是 iso8859-1（不是 cp936），
    GBK 中文会显示成 "¡£" 这类 Latin-1 乱码；由 exp3/sim/modelsim.tcl 里的
    PrefSource(encoding)=utf-8 让源窗口按 UTF-8 解码。
  * 绝对不要加 BOM：ModelSim 的 vlog 会把 BOM 当非法字符，
    报 "vlog-13067 ... non-printable character 0xef"，编译失败。

用法：
  python tools/rtl_encoding.py check    # 检查源码是否为 UTF-8 无 BOM
  python tools/rtl_encoding.py fix      # 把 GBK/BOM 的文件转成 UTF-8 无 BOM（转完要提交）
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
    """返回 (编码名, 是否合规)。合规 = UTF-8 无 BOM（纯 ASCII 也算合规）。"""
    if raw[:3] == BOM:
        return "utf-8-bom", False
    try:
        raw.decode("utf-8")
        return ("ascii" if all(b < 128 for b in raw) else "utf-8"), True
    except UnicodeDecodeError:
        pass
    try:
        raw.decode("gbk")
        return "gbk", False            # GBK：Quartus 和 ModelSim 里都会乱码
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
    print("\n共 %d 个文件，%d 个不合规（应为 UTF-8 无 BOM）" % (len(files), bad))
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
        if enc == "utf-8-bom":
            text = raw[3:].decode("utf-8")
        elif enc == "gbk":
            text = raw.decode("gbk")
        else:
            print("!!   %-52s 无法识别编码，请手工处理" % os.path.relpath(path, ROOT))
            continue
        open(path, "wb").write(text.encode("utf-8"))
        print("done %-52s %s -> utf-8" % (os.path.relpath(path, ROOT), enc))
    return 0


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in ("check", "fix"):
        print(__doc__)
        return 2
    return cmd_check() if sys.argv[1] == "check" else cmd_fix()


if __name__ == "__main__":
    sys.exit(main())
