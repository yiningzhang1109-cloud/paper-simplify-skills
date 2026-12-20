#!/usr/bin/env python3
"""读图辅助工具：定位图、渲染页面、裁剪面板、取文本层里的坐标轴刻度。

依赖：pypdfium2、pdfplumber、pillow（缺了请先 pip install）。

用法：
  python3 figure_tool.py where  <论文.pdf> "Fig. 3"
      找到图注所在的页，并提示该页文本层里有没有小号数字（有的话刻度可能能直接取到）。
  python3 figure_tool.py page   <论文.pdf> <页码> --out 页.png [--max-px 1200]
      渲染整页并叠加 10% 网格（标出 0.0–1.0 的比例刻度），用来决定裁剪框。
  python3 figure_tool.py ticks  <论文.pdf> <页码> --box x0,y0,x1,y1
      列出裁剪框内文本层的词和位置（比例坐标）。能取到刻度就不用看图。
  python3 figure_tool.py crop   <论文.pdf> <页码> --box x0,y0,x1,y1 --out 面板.png [--max-px 1500]
      把裁剪框内的区域渲染成图片。长边不超过 max-px（再大模型也会缩小，白白浪费）。
坐标 box 用页面比例：x 从左到右 0–1，y 从上到下 0–1。
读图规则：先试 ticks；取不到再 crop；每个读图条目最多看两张图。
"""
import argparse, re, sys

def _box(s):
    v = [float(x) for x in s.split(',')]
    if len(v) != 4 or not (0 <= v[0] < v[2] <= 1 and 0 <= v[1] < v[3] <= 1):
        sys.exit('--box 需要 x0,y0,x1,y1，且都在 0–1 之间，x0<x1，y0<y1')
    return v

def _render(pdf_path, pno, scale):
    import pypdfium2 as pdfium
    pdf = pdfium.PdfDocument(pdf_path)
    if not (1 <= pno <= len(pdf)):
        sys.exit(f'页码超出范围，这份 PDF 共 {len(pdf)} 页')
    page = pdf[pno - 1]
    return page.render(scale=scale).to_pil(), page.get_size()

def cmd_where(a):
    import pdfplumber
    key = a.label.strip()
    num = re.sub(r'^(fig(ure)?s?\.?\s*)', '', key, flags=re.I)
    pat = re.compile(r'^\s*(fig(ure)?\.?\s*' + re.escape(num) + r')(?![0-9A-Za-z])', re.I)
    hits = 0
    with pdfplumber.open(a.pdf) as pdf:
        for i, pg in enumerate(pdf.pages, 1):
            words = pg.extract_words()
            small = [w for w in words if re.fullmatch(r'[-−–]?\d+(\.\d+)?', w['text']) and (w['bottom'] - w['top']) < 7.5]
            lines = (pg.extract_text() or '').split('\n')
            for ln in lines:
                if pat.match(ln):
                    hits += 1
                    print(f'第 {i} 页 | 图片数 {len(pg.images)} | 文本层小号数字 {len(small)} | 图注开头：{ln[:120]}')
                    break
    if not hits:
        print('没有找到以该标签开头的图注行。试试 "Figure 3"、"Fig. 3" 或只写 "3"。')
    else:
        print('提示：小号数字多（比如 20 以上）说明这一页的图很可能是矢量图，刻度能从文本层直接取到（用 ticks）；接近 0 说明是位图，只能看图。')

def cmd_page(a):
    from PIL import ImageDraw
    im, (w, h) = _render(a.pdf, a.page, 2.0)
    s = min(1.0, a.max_px / max(im.size))
    if s < 1:
        im = im.resize((int(im.size[0] * s), int(im.size[1] * s)))
    d = ImageDraw.Draw(im)
    W, H = im.size
    for k in range(1, 10):
        x, y = int(W * k / 10), int(H * k / 10)
        d.line([(x, 0), (x, H)], fill=(255, 0, 0), width=1)
        d.line([(0, y), (W, y)], fill=(255, 0, 0), width=1)
        d.text((x + 2, 2), f'{k/10:.1f}', fill=(255, 0, 0))
        d.text((2, y + 2), f'{k/10:.1f}', fill=(255, 0, 0))
    im.save(a.out)
    print(f'已保存 {a.out}（{im.size[0]}x{im.size[1]}），红色网格每格 0.1。')

def cmd_ticks(a):
    import pdfplumber
    x0, y0, x1, y1 = _box(a.box)
    with pdfplumber.open(a.pdf) as pdf:
        pg = pdf.pages[a.page - 1]
        W, H = pg.width, pg.height
        ws = [w for w in pg.extract_words(keep_blank_chars=False)
              if x0 * W <= (w['x0'] + w['x1']) / 2 <= x1 * W and y0 * H <= (w['top'] + w['bottom']) / 2 <= y1 * H]
    if not ws:
        print('裁剪框内文本层没有词：这个区域是位图，需要用 crop 看图。')
        return
    ws.sort(key=lambda w: (round(w['top'] / 4), w['x0']))
    print(f'框内共 {len(ws)} 个词（x,y 为页面比例坐标）：')
    for w in ws:
        print(f"{w['text']}\tx={(w['x0']+w['x1'])/2/W:.3f}\ty={(w['top']+w['bottom'])/2/H:.3f}")

def cmd_crop(a):
    x0, y0, x1, y1 = _box(a.box)
    import pypdfium2 as pdfium
    pdf = pdfium.PdfDocument(a.pdf)
    page = pdf[a.page - 1]
    w, h = page.get_size()
    cw, ch = (x1 - x0) * w, (y1 - y0) * h
    scale = min(a.max_px / max(cw, ch), 6.0)
    im = page.render(scale=scale).to_pil()
    W, H = im.size
    im = im.crop((int(x0 * W), int(y0 * H), int(x1 * W), int(y1 * H)))
    im.save(a.out)
    print(f'已保存 {a.out}（{im.size[0]}x{im.size[1]}）')

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest='cmd', required=True)
    p = sp.add_parser('where'); p.add_argument('pdf'); p.add_argument('label'); p.set_defaults(f=cmd_where)
    p = sp.add_parser('page'); p.add_argument('pdf'); p.add_argument('page', type=int); p.add_argument('--out', required=True); p.add_argument('--max-px', type=int, default=1200); p.set_defaults(f=cmd_page)
    p = sp.add_parser('ticks'); p.add_argument('pdf'); p.add_argument('page', type=int); p.add_argument('--box', required=True); p.set_defaults(f=cmd_ticks)
    p = sp.add_parser('crop'); p.add_argument('pdf'); p.add_argument('page', type=int); p.add_argument('--box', required=True); p.add_argument('--out', required=True); p.add_argument('--max-px', type=int, default=1500); p.set_defaults(f=cmd_crop)
    a = ap.parse_args()
    a.f(a)

if __name__ == '__main__':
    main()
