"""Draw the argument displays in the page, with a compact layout for narrow screens."""
from html import escape
from math import atan2, degrees
import re

INK, BLUE, SOFT, TEAL, RED = "#13284b", "#204eb1", "#425977", "#076555", "#a12d3b"
PALE, MINT, BLUSH, LINE = "#eaf1ff", "#e0f5ef", "#fff0ee", "#b8cbed"
CLAIMS = (
    "If Andrew is in the Prado, then Andrew is in Madrid.",
    "Andrew is in the Prado.",
    "Andrew is in Madrid.",
    "If Andrew is in Madrid, then Andrew is in Spain.",
    "Andrew is in Madrid.",
    "Andrew is in Spain.",
)


class Drawing:
    """Keep coordinates in viewBox units. SVG exports need no fonts, IDs or external resources."""

    def __init__(self, width, height):
        self.width, self.height = width, height
        self.parts = []

    def box(self, x, y, w, h, fill, border="none", radius=12):
        self.parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" '
                          f'fill="{fill}" stroke="{border}" stroke-width="1.4"/>')

    def text(self, x, y, text, size=18, color=INK, weight=500, anchor="middle"):
        self.parts.append(f'<text x="{x}" y="{y + size * .335:.2f}" text-anchor="{anchor}" '
                          f'fill="{color}" font-size="{size}" font-weight="{weight}">{escape(text)}</text>')

    def line(self, points, color=BLUE, arrow=True, dotted=False):
        coords = " ".join(f"{x},{y}" for x, y in points)
        dash = ' stroke-dasharray="4 6"' if dotted else ""
        self.parts.append(f'<polyline points="{coords}" stroke="{color}" stroke-linejoin="round" '
                          f'stroke-linecap="round" stroke-width="2.2" fill="none"{dash}/>')
        if arrow:
            (a, b), (x, y) = points[-2:]
            angle = degrees(atan2(y - b, x - a))
            self.parts.append(f'<path d="M0 0 -10 -5 -10 5Z" fill="{color}" '
                              f'transform="translate({x} {y}) rotate({angle:.3f})"/>')

    def node(self, x, y, w, label, color=BLUE, fill=PALE, size=18, height=46):
        self.box(x - w / 2, y - height / 2, w, height, fill, radius=9)
        self.text(x, y, label, size, color, 650)

    def svg(self, title, alt, compact):
        variant = "compact" if compact else "wide"
        return (f'<svg xmlns="http://www.w3.org/2000/svg" class="plot {variant}" role="img" '
                f'viewBox="0 0 {self.width} {self.height}" font-family="DM, Arial, sans-serif">'
                f'<title>{escape(title)}</title><desc>{escape(alt)}</desc>' + "".join(self.parts) + "</svg>")


def reasoning(n, small):
    # Both readings use the same six lines. Change only the grouping and conclusion cues.
    d = Drawing(390, 414) if small else Drawing(790, 348)
    ys = [44, 110, 170, 244, 310, 370] if small else [34, 88, 142, 206, 260, 314]
    center = 158 if small else 317
    w = 308 if small else 603
    split = n == 1
    for i, (claim, y) in enumerate(zip(CLAIMS, ys), 1):
        result = i == 6 or (split and i == 3)
        fill, ink = (BLUE, "white") if result else ("white", INK)
        tall = small and i in (1, 4)
        h = 65 if tall else 48 if small else 46
        d.box(center - w / 2, y - h / 2, w, h, fill, BLUE if result else LINE, 9)
        x = 25 if small else 43
        d.box(x - 13, y - 13, 26, 26, "white" if result else PALE, radius=13)
        d.text(x, y, str(i), 15, BLUE, 700)
        rows = claim.replace(", then ", ",|then ").split("|") if tall else [claim]
        for j, row in enumerate(rows):
            d.text(x + 23, y + (2 * j - len(rows) + 1) * 11, row,
                   16 if small else 20, ink, 600 if result else 500, "start")
    for start, end in ([(0, 2), (3, 5)] if split else [(0, 5)]):
        edge = center + w / 2
        spine = edge + (23 if small else 51)
        turn = spine + (35 if small else 75)
        for y in ys[start:end]:
            d.line([(edge, y), (spine, y)], arrow=False)
        d.line([(spine, ys[start]), (spine, ys[end - 1])], arrow=False)
        mid = (ys[start] + ys[end - 1]) / 2
        d.line([(spine, mid), (turn, mid), (turn, ys[end]), (edge + 3, ys[end])])
        label = "A" if end == 2 else "B" if split else "C"
        d.text(turn - (18 if small else 10), mid - 17, label, 16 if small else 18, BLUE, 700)
    return d


def parts(small):
    # Orientation matches the paper. Each arrow goes from a part to its containing argument.
    xs = (32, 133, 250, 353) if small else (85, 277, 474, 685)
    d = Drawing(390 if small else 770, 354)
    places = {"I": (0, 35), "J": (0, 104), "K": (0, 213), "L": (0, 286),
              "D": (1, 61), "E": (1, 131), "F": (1, 195), "G": (1, 260), "H": (1, 324),
              "B": (2, 96), "C": (2, 242), "A": (3, 170)}
    for parent, children in (("D", "IJ"), ("F", "KL"), ("B", "DE"), ("C", "FGH"), ("A", "BC")):
        col, y = places[parent]
        for key in children:
            c, v = places[key]
            d.line([(xs[c] + 24, v), (xs[col] - 25, y)])
    for name, (col, y) in places.items():
        x = xs[col]
        parent = name in "BCDF"
        d.box(x - 22, y - 22, 44, 44, BLUE if name == "A" else PALE if parent else "white",
              BLUE if name == "A" else LINE, 22)
        d.text(x, y, name, 20, "white" if name == "A" else BLUE if parent else INK, 650)
    return d


def creation(n, small):
    # Parallel columns distinguish the contents of the argument from the processes that create it.
    d = Drawing(394 if small else 790, 395 if n == 6 else 335)
    left, right, width = (90, 304, 173) if small else (166, 624, 312)
    a, b = left + width / 2, right - width / 2
    mid = d.width / 2
    fs = 15 if small else 19

    def pair(y, name, act):
        d.node(left, y, width, name, size=fs)
        d.node(right, y, width, act, TEAL, MINT, fs)
        d.line([(a, y), (b - 3, y)], SOFT)
        if not small:
            d.text(mid, y - 15, "is created by", 15, SOFT, 600)

    def branch(x, y, target, label, color):
        mid_y = (y + target) / 2
        d.line([(x, y), (x, mid_y - 13)], color, False)
        d.text(x, mid_y, label, 14 if small else 16, color, 600)
        d.line([(x, mid_y + 13), (x, target)], color)

    pair(36, "Argument" if n == 4 else "Complex argument", "Act of creation" if small else "Act of argument creation")
    if n == 6:
        # Two branches of the same creation, never a chain from A to B.
        for x, color in ((left, BLUE), (right, TEAL)):
            half = 45 if small else 83
            d.line([(x, 59), (x, 69)], color, False)
            d.line([(x, 93), (x, 99)], color, False)
            d.text(x, 81, "has part" if color == BLUE else "has process part",
                   13 if small else 16, color, 600)
            d.line([(x - half, 120), (x - half, 99), (x + half, 99), (x + half, 120)], color, False)
            for side in [-1, 1]:
                xx = x + side * half
                letter, inputs, output = ("A", "1 + 2", "3") if side < 0 else ("B", "4 + 5", "6")
                d.line([(xx, 114), (xx, 127)], color)
                d.node(xx, 152, half * 2 - 8, ("Arg. " if color == BLUE else "Act ") + letter,
                       color, PALE if color == BLUE else MINT, fs)
                d.line([(xx, 175), (xx, 211)], color)
                d.box(xx - half + 4, 214, 2 * half - 8, 126, "white", LINE)
                d.text(xx, 237, "Lines" if color == BLUE else "Inferring", 14 if small else 17, color, 600)
                if color == BLUE:
                    d.text(xx, 281, "1, 2, 3" if side < 0 else "4, 5, 6", fs, INK, 600)
                else:
                    d.text(xx, 265, inputs, fs, INK, 600)
                    d.line([(xx, 280), (xx, 298)], TEAL)
                    d.text(xx, 317, output, fs, TEAL, 700)
        d.text(mid, 370, "3 and 5 express “Andrew is in Madrid.”", fs, BLUE, 600)
    else:
        branch(left, 59, 128, "has part", BLUE)
        branch(right, 59, 128, "has process part", TEAL)
        d.node(right, 154, width, "Act of inferring", TEAL, MINT, fs)
        d.node(left, 154, width, "1 + 2" if n == 4 else "1 + 2 + 3 + 4 + 5", size=fs)
        d.line([(a, 154), (b - 3, 154)])
        d.line([(right, 177), (right, 256), (a + 3, 256)], TEAL)
        d.node(left, 256, width, "3  ·  Madrid" if n == 4 else "6  ·  Spain", BLUE, PALE, fs)
        d.text(left, 196, "Input lines", 15, BLUE, 600)
        d.text(left, 298, "Output line", 15, BLUE, 600)
        if not small:
            d.text(mid, 139, "input", 15, BLUE, 600)
            d.text(mid, 241, "output", 15, TEAL, 600)
    return d


def hierarchy(small):
    d = Drawing(390 if small else 790, 370)
    x, w = (90, 168) if small else (187, 320)
    y, u = (291, 189) if small else (588, 356)
    fs = 15 if small else 19
    d.node(x, 52, w, "Process · BFO", INK, "#e9edf4", fs)
    d.node(x, 184, w, "Act · CCO", size=fs)
    d.node(x, 316, w, "Language act", "white", BLUE, fs)
    for level in (316, 184):
        d.line([(x, level - 23), (x, level - 106)], SOFT)
        d.text(x + 12, level - 64, "is a", fs - 1, SOFT, 500, "start")
    for i, label in enumerate(("Arguing", "Argument creation", "Accepting", "Affirming", "Inferring")):
        yy = 37 + i * 74
        d.node(y, yy, u, (label if small else "Act of " + label.lower()), TEAL, MINT, fs)
        pivot = (x + w / 2 + y - u / 2) / 2
        d.line([(y - u / 2, yy), (pivot, yy), (pivot, 316)], TEAL, False)
    d.line([(pivot, 316), (x + w / 2 + 1, 316)], TEAL)
    if not small:
        d.text(pivot + 9, 290, "is a", 16, TEAL, 600, "start")
    return d


def opposition(n, small):
    d = Drawing(398 if small else 790, 330)
    left, right, w = (77, 321, 142) if small else (144, 646, 256)
    fs = 15 if small else 19
    broad = n == 9
    for x, title in ((left, "Argument A"), (right, "Argument B")):
        d.text(x, 29, title, fs + 2, INK, 650)
        d.text(x, 56, "Target" if x == left else "Counterargument", fs - 1, SOFT)
        for i, label in enumerate(("Premise 1", "Premise 2", "Conclusion")):
            highlight = (x == left and (i == 2 or broad)) or (x == right and i == 2)
            d.node(x, 109 + i * 87, w, label, RED if highlight else BLUE, BLUSH if highlight else PALE, fs, 55)
    for target in ([109, 196, 283] if broad else [283]):
        d.line([(right - w / 2, 283), (left + w / 2 + 2, target)], RED, dotted=broad)
    d.text(d.width / 2, 306 if broad else 260, "opposes?" if broad else "opposes",
           15 if small else 18, RED, 650)
    return d


def fact_check(small):
    d = Drawing(390 if small else 770, 370)
    cx = d.width / 2
    offset = 110 if small else 221
    for sign in (-1, 1):
        x = cx + sign * offset
        d.line([(cx + sign * 50, 295), (x, 231)], SOFT)
        d.line([(x, 139), (cx + sign * 50, 78)], SOFT)
        w = 158 if small else 218
        d.box(x - w / 2, 139, w, 92, BLUSH, radius=9)
        d.text(x, 168, "⟨c, Y⟩" if sign < 0 else "⟨X, e⟩", 22, RED, 650)
        d.text(x, 204, "Y opposes c?" if sign < 0 else "e opposes X?", 16 if small else 18, RED, 550)
    d.node(cx, 53, 152 if small else 215, "⟨X, Y⟩", RED, BLUSH, 22, 54)
    d.text(cx, 12, "Y opposes X?", 16 if small else 19, RED, 600)
    d.node(cx, 322, 152 if small else 215, "⟨c, e⟩", "white", BLUE, 22, 54)
    d.text(cx, 358, "Given tag · e opposes c", 16 if small else 19, BLUE, 600)
    return d


# Bracketed terms link to the registry. Resolve them by label so that a stale link fails the build.
FIGURES = [
    ("Two linked inferences", 17,
     "Lines 1 and 2 yield 3 in Simple-A. Lines 4 and 5 yield 6 in Simple-B.",
     "Where is Andrew? In Simple-A, lines 1 and 2 establish that he is in Madrid. "
     "The [conclusion] on line 3 serves as a [premise] on line 5 of Simple-B. "
     "The second inference places him in Spain."),
    ("One overall inference", 17,
     "In argument C, lines 1 through 5 jointly lead to line 6.",
     "Keep the same six lines and change the grouping. In argument C, lines 1–5 are inputs to "
     "one [act of inferring]. Only line 6 serves as its conclusion. "
     "Lines 3 and 5 still express the same [sentence content]."),
    ("Parts of an argument", 18,
     "I and J belong to D. D and E belong to B. K and L belong to F. F, G and H belong to C. B and C belong to A.",
     "Each arrow points from a part to a larger [argument]. Follow I through D and B to A. "
     "I is also part of A. This diagram shows how a [complex argument] is composed. "
     "The arrows here say nothing about which conclusions follow."),
    ("Creating an argument", 20,
     "A simple argument is created by an act of argument creation. Inferring Madrid from lines 1 and 2 is part of that act.",
     "The [argument] on the left [is created by] the act on the right. The [act of inferring] "
     "is one part of that process. It takes the two premises about the Prado as inputs "
     "and yields the conclusion that Andrew is in Madrid."),
    ("Creating the whole", 20,
     "An act of argument creation includes the overall inference from lines 1 through 5 to line 6.",
     "Now consider the [complex argument] as a whole. The [act of argument creation] includes "
     "an inference from lines 1–5 to line 6, the conclusion that Andrew is in Spain. "
     "Figure 6 shows how the two smaller arguments were created."),
    ("Creating the parts", 21,
     "Arguments A and B are parts of the complex argument. Creation acts A and B each include a separate inference.",
     "Act A creates argument A and act B creates argument B. The [sentence content] “Andrew is in Madrid” "
     "is the output of the first inference and an input to the second. In the complex argument, "
     "it serves as a [subconclusion]."),
    ("Language acts", 23,
     "Arguing, creating an argument, accepting, affirming and inferring are kinds of language act. "
     "A language act is a CCO act and therefore a BFO process.",
     "A person can present an existing argument or create one while arguing. ARGO distinguishes "
     "the [act of arguing] from the [act of argument creation]. Both are kinds of [language act]. "
     "The paper’s “act of supposing” appears in ARGO as [act of accepting]."),
    ("Narrow counterargument", 27,
     "A solid arrow runs from B’s conclusion to A’s conclusion.",
     "B’s conclusion [contradicts] A’s conclusion. If A concludes that Andrew is in Madrid, "
     "B might conclude that he is outside Madrid at that same time. The arrow points "
     "to the sentence content that B [opposes]."),
    ("Broad counterargument", 28,
     "Dotted arrows mark possible targets in A, including either premise or the conclusion.",
     "Suppose a ticket scan is the reason to think Andrew entered the Prado. "
     "B establishes that the scanner was faulty. This [undermines] a reason for accepting A’s [premise] "
     "while leaving open whether Andrew entered. The dotted arrows show possible targets."),
    ("Fact-checking in context", 36,
     "Claim c is part of X and evidence e is part of Y. Starting from c and e, compare c with Y, X with e, and X with Y.",
     "Claim c in argument X places Tom at the grocery store. Evidence e in argument Y places him at home. "
     "Follow the part–whole arrows upward. If Y says Tom lives in the store, the apparent conflict disappears. "
     "The three questions test whether the [opposes] tag still fits. ARGO does not infer those tags automatically."),
]


def gallery(labels):
    links, options, figures = [], [], []

    def term(match):
        label = match.group(1)
        return f'<a href="#{labels[label]}">{label}</a>'

    for n, (title, page, alt, caption) in enumerate(FIGURES, 1):
        def layout(small):
            if n <= 2:
                return reasoning(n, small)
            if n == 3:
                return parts(small)
            if n <= 6:
                return creation(n, small)
            if n == 7:
                return hierarchy(small)
            if n <= 9:
                return opposition(n, small)
            return fact_check(small)

        key = f"figure-{n}"
        links.append(f'<a href="#{key}"><span>{n:02}</span>{title}</a>')
        options.append(f'<option value="{key}">{n:02} · {title}</option>')
        if n <= 2:
            alt = " ".join(f"{i}. {claim}" for i, claim in enumerate(CLAIMS, 1)) + " " + alt
        diagrams = "".join(layout(s).svg(title, alt, s) for s in (False, True))
        notes = re.sub(r"\[([a-z ]+)\]", term, escape(caption))
        if n in (4, 5, 6):
            lines = "".join(f"<li>{escape(c)}</li>" for c in CLAIMS[:3 if n == 4 else 6])
            notes += (f'<details><summary>Read the numbered lines</summary><ol>{lines}</ol></details>')
        figures.append(f"""<figure id="{key}" aria-labelledby="{key}-title">
          <div class="plate-title"><span>Fig. {n}</span><h3 id="{key}-title">{title}</h3></div>
          <div class="drawing">{diagrams}</div>
          <figcaption>{notes}</figcaption>
          <div class="folio">Manuscript · p. {page}</div>
        </figure>""")
    return f"""<section id="displays" class="wrap section" aria-labelledby="plates-title">
      <div class="vhead">
        <h2 id="plates-title">Argument displays</h2>
        <div class="pager js" role="group" aria-label="Browse figures">
          <button type="button" id="back-plate" aria-label="Previous figure"><svg class="icon" aria-hidden="true"><use href="#chevron"/></svg></button>
          <span id="position" role="status"></span>
          <button type="button" id="next-plate" aria-label="Next figure"><svg class="icon" aria-hidden="true"><use href="#chevron"/></svg></button>
        </div>
      </div>
      <div class="atlas">
        <div class="plate-index" role="navigation" aria-label="Figure index">{"".join(links)}</div>
        <label class="category plate-picker"><select id="plate-picker" aria-label="Choose a figure">{"".join(options)}</select>
          <svg class="icon" aria-hidden="true"><use href="#chevron"/></svg></label>
        <div class="sheet">
          {"".join(figures)}
          <div class="plate-tools js">
            <button type="button" id="copy-plate" class="copy"><svg class="icon" aria-hidden="true"><use href="#object"/></svg>Copy link</button>
            <button type="button" id="save-plate" class="copy"><svg class="icon" aria-hidden="true"><use href="#download"/></svg>Save SVG</button>
          </div>
        </div>
      </div>
      <p class="credit">Adapted from John Beverley et al., <cite>ARGO: A Reference Ontology for Arguments</cite>
        (2026 manuscript), figures 1–10.</p>
    </section>"""
