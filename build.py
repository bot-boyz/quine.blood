#!/usr/bin/env python3
"""Generates quine.blood: Blood source laid out in the shape of the Blood logo's drop.

The drop is the first path of docs/assets/blood.svg in anomalyco/blood:
  M494.75 307.36a20 20 0 0 1 34.5 0L648.24 510a158 158 0 1 1-272.48 0Z

Every row of the file is either code or one string of the array `d`. Joined, `d` holds
the code rows, with ~ standing for a double quote. The program prints code rows from `d`
and string rows as themselves, indenting each row by a letter of `k` (0 = none).
"""
import math, re

CX, R, r = 512, 158, 20
CY = 510 + math.sqrt(R**2 - 136.24**2)     # belly centre
TY = 307.36 + math.sqrt(r**2 - 17.25**2)   # tip centre
TOP, BOTTOM = TY - r, CY + R
CELL = 0.5                                 # terminal cell width / height
FILL = "blood."

HEAD = "pub fn main()needs{std.sys.Stdio}fails{std.sys.IoError}{" \
       "let o=std.bytes.Bytes.new();let p:u64=0;let d:Vec<str>=["
TAIL = "];let k=\"%(k)s\";let c=std.text.join(d,\"\");for i in 0..%(rows)d{" \
       "let m=(k.byte(i)-48).to_u64();let n=%(w)d-2*m;" \
       "for _ in 0..m{o.push_byte(32)};" \
       "if i>=%(a)d&&i<%(b)d{o.push_byte(34);o.push_str(d[i-%(a)d]);o.push_byte(34);o.push_byte(44)}" \
       "else{for j in p..p+n{let x=c.byte(j);o.push_byte(if x==126{34}else{x})};p+=n};" \
       "o.push_byte(10)};std.sys.Stdio.write_out(o)?}"

# Dotted paths and calls stay whole: a newline before `.` or `(` can end a statement.
TOKEN = re.compile(r'"[^"]*"|pub fn|main\(|[A-Za-z_][\w.]*[(\[]?|\d+|\.\.|&&|>=|==|\+=|[.]\w+\(?|\S| ')


def half_width(y):
    if y < 307.36: return math.sqrt(max(0, r**2 - (y - TY)**2))
    if y < 510: return 17.25 + (y - 307.36) * (136.24 - 17.25) / (510 - 307.36)
    return math.sqrt(max(0, R**2 - (y - CY)**2))


def indents(w):
    rows = round(w * (BOTTOM - TOP) / (2 * R) * CELL)
    dy = (BOTTOM - TOP) / rows
    return [min(w // 2 - 1, round(w / 2 * (1 - half_width(TOP + (i + .5) * dy) / R))) for i in range(rows)]


def comment(n):
    return ("//" + FILL * n)[:n]


def pack(src, widths):
    """Break src into rows of exactly these widths, with the least comment filler."""
    toks = TOKEN.findall(src)
    assert "".join(toks) == src
    best = {0: (0, [])}
    for ri, w in enumerate(widths):
        nxt = {}
        for at, (cost, rows) in best.items():
            i = at + 1 if at < len(toks) and toks[at] == " " else at
            options = [(i, "")]
            line = ""
            while i < len(toks) and len(line) + len(toks[i]) <= w:
                line += toks[i]
                i += 1
                if not line.endswith(" "): options.append((i, line))
            for j, line in options:
                slack = w - len(line)
                if slack == 1:
                    # `;` or `{` followed by a space reads as ordinary code.
                    gap = max(line.rfind(c, 0, -1) for c in ";{},=")
                    if gap < 0 or '"' in line[gap:]: continue
                    line, c = line[:gap + 1] + " " + line[gap + 1:], 1
                else:
                    line, c = line + comment(slack), 3 + slack if slack else 0
                if j not in nxt or cost + c < nxt[j][0]: nxt[j] = (cost + c, rows + [line])
        best = nxt
    return best.get(len(toks))


def build(w):
    ms = indents(w)
    widths = [w - 2 * m for m in ms]
    rows = len(ms)
    k = "".join(chr(48 + m) for m in ms)
    found = None
    for a in range(1, rows):
        for b in range(a + 1, rows):
            code = sum(widths[:a]) + sum(widths[b:])
            room = sum(widths[a:b]) - 3 * (b - a)
            if room < code: continue
            v = dict(k=k, rows=rows, w=w, a=a, b=b)
            head, tail = pack(HEAD % v, widths[:a]), pack(TAIL % v, widths[b:])
            if head and tail and (not found or head[0] + tail[0] < found[0]):
                data = "".join(head[1] + tail[1]).replace('"', "~")
                data += (FILL * room)[:room - code]
                body, at = [], 0
                for n in widths[a:b]:
                    body.append('"%s",' % data[at:at + n - 3])
                    at += n - 3
                found = (head[0] + tail[0], head[1] + body + tail[1], a, b)
            break  # a larger b only adds padding
    if found:
        return found[0], "".join(" " * m + l + "\n" for m, l in zip(ms, found[1]))


layouts = [(*out, w) for w in range(40, 70) if (out := build(w))]
cost, text, w = min(layouts)
open("quine.blood", "w").write(text)
print(f"width {w}, layout cost {cost}")
