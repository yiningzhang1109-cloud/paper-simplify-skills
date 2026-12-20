#!/usr/bin/env bash
# 把论文简化 skill 套件安装到当前项目文件夹。
# 用法（在你的项目文件夹里运行）：
#   git clone --depth 1 <仓库地址> /tmp/paper-simplify-skills && bash /tmp/paper-simplify-skills/install.sh
set -euo pipefail

SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEST="$(pwd)"
SKILLS="paper-simplify paper-review paper-revise"

if [ ! -d "$SRC/.agents/skills" ]; then
  echo "找不到 $SRC/.agents/skills，请确认是从完整克隆的仓库运行。" >&2
  exit 1
fi
if [ "$SRC" = "$DEST" ]; then
  echo "请在你自己的项目文件夹里运行，不要在仓库文件夹里运行。" >&2
  exit 1
fi

echo "安装到：$DEST"
mkdir -p "$DEST/.agents/skills" "$DEST/paper" "$DEST/输出"

for s in $SKILLS; do
  target="$DEST/.agents/skills/$s"
  if [ -d "$target" ]; then
    printf "已存在 %s，覆盖吗？[y/N] " ".agents/skills/$s"
    { read -r ans </dev/tty; } 2>/dev/null || ans=""
    case "$ans" in
      y|Y) rm -rf "$target" ;;
      *) echo "跳过 $s"; continue ;;
    esac
  fi
  cp -R "$SRC/.agents/skills/$s" "$target"
  echo "已安装 $s"
done

if command -v python3 >/dev/null 2>&1; then
  echo "检查 Python 依赖（pypdfium2、pdfplumber、pillow）……"
  if ! python3 -c "import pypdfium2, pdfplumber, PIL" >/dev/null 2>&1; then
    python3 -m pip install --user pypdfium2 pdfplumber pillow \
      || echo "依赖安装失败，请手动运行：pip install pypdfium2 pdfplumber pillow" >&2
  else
    echo "依赖已齐全。"
  fi
else
  echo "没有找到 python3：词表检查和读图工具需要它，请先安装 Python 3。" >&2
fi

echo
echo "完成。把论文 PDF 放进 paper/，在 AI agent 里打开本项目，输入 /paper-simplify 开始。"
