#!/usr/bin/env python3
"""Generates quine.blood: Blood source laid out in the shape of the Blood logo's drop.

The drop is the first path of docs/assets/blood.svg in anomalyco/blood:
  M494.75 307.36a20 20 0 0 1 34.5 0L648.24 510a158 158 0 1 1-272.48 0Z

The file is HEAD "DATA" TAIL. DATA is a multi-line string encoding HEAD and TAIL:
  A-R  a newline, then 0-17 spaces of indent
  ~    a space
  ^    DATA itself, in quotes
Whitespace in DATA is only layout, so the string prints verbatim and decodes unchanged.

Rows can only break between tokens, so the search rephrases the program (arm order,
names, optional punctuation) until every row fills exactly.
"""
import itertools, math, random, re, subprocess, sys, tempfile, time
from multiprocessing import Pool

R, r = 158, 20
CY = 510 + math.sqrt(R**2 - 136.24**2)     # belly centre
TY = 307.36 + math.sqrt(r**2 - 17.25**2)   # tip centre
TOP, BOTTOM = TY - r, CY + R
LEN = "000"                                # stands for DATA's length until it is known
MAX_COST = 12                              # cost: padding, plus spare spaces squared per row
SEARCH_SECONDS = 20
CELL = 0.5                                 # terminal cell width / height

# Dotted calls and `pub fn` stay whole: Blood rejects a newline inside them.
TOKEN = re.compile(r"std\.sys\.Stdio\.write_out\(|\w+\.push(?:_bytes)?\(|main\(|pub fn|\w+|\.\.|&&|=>|->|\?\?|\S| ")


def half_width(y):
    if y < 307.36: return math.sqrt(max(0, r**2 - (y - TY)**2))
    if y < 510: return 17.25 + (y - 307.36) * (136.24 - 17.25) / (510 - 307.36)
    return math.sqrt(max(0, R**2 - (y - CY)**2))


def shapes():
    for w in range(28, 38):
        ideal = w * (BOTTOM - TOP) / (2 * R) * CELL
        seen = set()
        for n in (math.floor(ideal), math.ceil(ideal)):
            for phase in range(30, 71):
                dy = (BOTTOM - TOP) / n
                ms = tuple(min((w - 1) // 2, round(w / 2 * (1 - half_width(TOP + (i + phase / 100) * dy) / R))) for i in range(n))
                if ms not in seen and max(ms) < 18 and min(ms) == 0:
                    seen.add(ms)
                    yield w, ms


def heads():
    for s in ("me", "it", "src", "ink"):
        yield s, f"const {s}:[u8;{LEN}]=b"


def tails(s):
    opt = lambda text: ("", text)
    for o, x, q, n in itertools.product(("o", "up", "out"), ("x", "by", "hue"), opt(";"), opt(";")):
        arms = [f"94=>{{{o}.push(34);{o}.push_bytes({s});{o}.push(34){q}}}", f"126=>{o}.push(32)", "10|32=>()",
                f"_ if {x}>64&&{x}<83=>{{{o}.push(10);for _ in 65..{x}{{{o}.push(32)}}{n}}}"]
        for order, pub, ret, comma, end in itertools.product(
                itertools.permutations(arms), opt("pub "), opt("->()"), opt(","), opt(";")):
            yield (f";{pub}fn main(){ret}needs{{std.sys.Stdio}}{{std.sys.Stdio.write_out({{let {o}:Vec<u8>=[];"
                   f"for {x} in {s}{{match {x}{{{','.join(order)},_=>{o}.push({x}){comma}}}}};{o}}})??(){end}}}")


def fit(toks, w):
    """The row holding exactly these tokens, as (cost, text), or None. Up to two spaces may be added."""
    slack = w - sum(map(len, toks))
    if slack == 0: return 0, "".join(toks)
    gaps = [i for i in range(1, len(toks)) if toks[i - 1] in ("=>", ",", ";", "{", "=", "&&") or toks[i] in ("=>", "{", "=", "&&")]
    gaps = [i for i in gaps if " " not in toks[i - 1:i + 1]]
    if slack not in (1, 2) or len(gaps) < slack: return
    chosen = {gaps[0], gaps[-1]} if slack == 2 else {gaps[len(gaps) // 2]}
    return slack**2, "".join(" " * (i in chosen) + t for i, t in enumerate(toks))


def pack_head(src, widths):
    """Yields (cost, full rows, start of the row the string opens in)."""
    toks = TOKEN.findall(src)
    def go(at, ri, cost, rows):
        rest = "".join(toks[at:])
        if len(rest) + 2 <= widths[ri]:
            yield cost, rows, rest
            return
        for j in range(at + 1, len(toks)):
            if sum(map(len, toks[at:j])) > widths[ri]: break
            got = fit(toks[at:j], widths[ri]) if toks[j - 1] != " " else None
            if got: yield from go(j + (toks[j] == " "), ri + 1, cost + got[0], rows + [got[1]])
    yield from go(0, 0, 0, [])


def pack_tail(src, widths):
    """Yields (cost, end of the row the string closes in, full rows)."""
    toks = TOKEN.findall(src)
    size = [0, *itertools.accumulate(map(len, toks))]
    # Cheapest packing for each (tokens left to place, characters used below them).
    states = {(len(toks), 0): (0, ())}
    for ri in range(len(widths) - 1, 0, -1):
        above = {}
        for (end, used), (cost, rows) in states.items():
            if size[end] < widths[ri]:
                yield cost, "".join(toks[:end]), list(rows)
            for i in range(end - 1, 0, -1):
                if size[end] - size[i] > widths[ri]: break
                if size[end] - size[i] < widths[ri] - 2 or toks[i] == " ": continue
                got = fit(toks[i:end], widths[ri])
                if not got or cost + got[0] > MAX_COST: continue
                key = i - (toks[i - 1] == " "), used + widths[ri]
                new = cost + got[0], (got[1], *rows)
                if key not in above or new < above[key]: above[key] = new
        states = above
        if not states: return


def assemble(ms, widths, head, tail):
    """(padding used, the whole file), or None if the string cannot fill the gap."""
    _, hrows, hlast = head
    _, tfirst, trows = tail
    a, b = len(hrows), len(ms) - len(trows) - 1
    if a >= b: return
    room = sum(widths[a:b + 1]) - len(hlast) - len(tfirst) - 2
    mark = lambda rows, at: "".join(chr(65 + ms[at + i]) + row for i, row in enumerate(rows))
    data = (mark(hrows + [hlast], 0) + "^" + tfirst + mark(trows, b + 1) + "A").replace(" ", "~")
    if not 0 <= room - len(data) <= 12: return
    # An indent can also be spelled one letter lower plus a ~, which pads DATA by one.
    pad = room - len(data)
    for _ in range(pad):
        data = re.sub("[B-R]", lambda c: chr(ord(c[0]) - 1) + "~", data, count=1)
    flat = "".join(hrows) + hlast + '"' + data + '"' + tfirst + "".join(trows)
    out, at = "", 0
    for m, w in zip(ms, widths):
        out += "\n" + " " * m + flat[at:at + w]
        at += w
    out += "\n"
    return pad, out.replace(LEN, str(len(out.split('"')[1])))


def is_quine(text):
    with tempfile.NamedTemporaryFile("w", suffix=".blood") as f:
        f.write(text)
        f.flush()
        return subprocess.run(["blood", "run", f.name], capture_output=True).stdout == text.encode()


def layouts(shape):
    """Every exact layout for one shape, as (cost, width, text)."""
    w, ms = shape
    widths = [w - 2 * m for m in ms]
    found = []
    stop = time.monotonic() + SEARCH_SECONDS
    for s, head_src in heads():
        for head in pack_head(head_src, widths):
            for tail_src in random.Random(0).sample(all_tails := list(tails(s)), len(all_tails)):
                if time.monotonic() > stop: return found
                # Both sources appear twice; the slop covers indent marks and spaces.
                if abs(2 * (len(head_src) + len(tail_src)) + 14 - sum(widths)) > 24: continue
                for tail in pack_tail(tail_src, widths):
                    made = assemble(ms, widths, head, tail)
                    if made: found.append((head[0] + tail[0] + made[0], w, made[1]))
    return found


if __name__ == "__main__":
    with Pool() as pool:
        found = sorted(itertools.chain.from_iterable(pool.imap_unordered(layouts, shapes())))
    print(f"{len(found)} candidates")
    for cost, w, text in found[:20]:
        if is_quine(text):
            open("quine.blood", "w").write(text)
            sys.exit(print(f"width {w}, cost {cost}"))
    sys.exit("no layout found")
