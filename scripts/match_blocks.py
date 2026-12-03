#!/usr/bin/env python3
# sf-blocks 2026.12.03.2: master copy. Projects that use it (civic-joy-fund/block-party, burritojustice/sf-striping)
# keep their own copies; change it here, bump VERSION, then copy it into them.
"""
Match free-text block descriptions ("Sanchez between 27th St and Duncan", "100 block of Winfield",
"300 Otsego Ave", "Haight and Masonic") to San Francisco street segments (CNNs).

Usage (from the repo root):
  python3 scripts/match_blocks.py applications.csv
  python3 scripts/match_blocks.py applications.csv --column "Block you want to party on" --out matched.csv
  python3 scripts/match_blocks.py intersections.csv --street Street --cross Cross

With --street and --cross, the street names are already in two columns: one cross street ("Hayes",
"Octavia") is read as an intersection, two ("Sansome", "Bush and Sutter") as the block between them.
--cross2 names a column holding the second cross street, if there is one.

Reads data/streets.json (built by scripts/build_data.py). Standard library only.

Output: every input column, plus one row per location found in the description (a row that names
two blocks becomes two rows). Rows where nothing could be matched are kept, with an explanation.

  source_row      1-based row number in the input file
  part / parts    which location in that row (1 of 2, ...)
  matched_text    the piece of the description this row came from
  type            block or intersection
  cnn             CNN(s) of the matched block segment(s) or intersection(s), separated by ";"
  nearby_cnns     for intersections: the blocks touching it
  street          street name (city spelling)
  from_street     first cross street
  to_street       second cross street
  address_low / address_high   lowest and highest address on the matched segment(s)
  address_ranges  per-segment ranges, even range first ("900-988, 901-989"), separated by ";"
  supervisor_district, nhood
  wkt             LINESTRING / MULTILINESTRING for blocks, POINT / MULTIPOINT for intersections (WGS84)
  confidence      high / medium / low / none
  method          how it was matched: between, block, address, intersection, street_only, none
  notes           warnings, fuzzy spelling fixes, or why it couldn't be matched
"""
import argparse, csv, difflib, heapq, json, math, os, re, sys
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXCLUDED_LAYERS = {"FREEWAYS", "PAPER", "PAPER_FWYS", "PAPER_WATER", "PSEUDO", "PRIVATE_PARKING"}

SUFFIXES = {
    "street": "st", "streets": "st", "st": "st", "str": "st",
    "avenue": "ave", "avenues": "ave", "ave": "ave", "av": "ave",
    "boulevard": "blvd", "blvd": "blvd", "terrace": "ter", "ter": "ter",
    "court": "ct", "ct": "ct", "way": "way", "wy": "way", "place": "pl", "pl": "pl",
    "drive": "dr", "dr": "dr", "alley": "aly", "aly": "aly", "lane": "ln", "ln": "ln",
    "road": "rd", "rd": "rd", "circle": "cir", "cir": "cir", "plaza": "plz", "plz": "plz",
    "highway": "hwy", "hwy": "hwy", "row": "row", "walk": "walk", "loop": "loop",
}
ONES = ["", "first", "second", "third", "fourth", "fifth", "sixth", "seventh", "eighth", "ninth"]
TEENS = ["tenth", "eleventh", "twelfth", "thirteenth", "fourteenth", "fifteenth", "sixteenth",
         "seventeenth", "eighteenth", "nineteenth"]
TENS_ORD = {2: "twentieth", 3: "thirtieth", 4: "fortieth"}
TENS = {2: "twenty", 3: "thirty", 4: "forty"}


def ordinal(n):
    if 11 <= n % 100 <= 13:
        return f"{n}th"
    return f"{n}" + {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")


ORD_WORDS = {}
for n in range(1, 50):
    if n < 10: w = ONES[n]
    elif n < 20: w = TEENS[n - 10]
    elif n % 10 == 0: w = TENS_ORD[n // 10]
    else: w = TENS[n // 10] + ONES[n % 10]
    ORD_WORDS[w] = ordinal(n)


# ---------------------------------------------------------------- data
def load(path):
    raw = json.load(open(path, encoding="utf-8"))
    S, F = raw["strings"], {f: i for i, f in enumerate(raw["seg_fields"])}
    NF = {f: i for i, f in enumerate(raw["node_fields"])}
    node_streets = {n[NF["cnn"]]: {S[i] for i in n[NF["streets"]]} for n in raw["nodes"]}
    segs = []
    for r in raw["segs"]:
        g, pts, x, y = r[F["geom"]], [], 0, 0
        for i in range(0, len(g), 2):
            if i == 0: x, y = g[0], g[1]
            else: x, y = x + g[i], y + g[i + 1]
            pts.append((x / 1e5, y / 1e5))
        layer, flags = S[r[F["layer"]]], r[F["flags"]]
        if not flags & 1 or layer in EXCLUDED_LAYERS:
            continue
        length = sum(math.hypot((b[0] - a[0]) * 88000, (b[1] - a[1]) * 111320) for a, b in zip(pts, pts[1:]))
        segs.append(dict(
            cnn=r[F["cnn"]], street=S[r[F["streetname"]]], f=S[r[F["f_st"]]], t=S[r[F["t_st"]]],
            lf=(r[F["lf_fadd"]], r[F["lf_toadd"]]), rt=(r[F["rt_fadd"]], r[F["rt_toadd"]]),
            fn=r[F["f_node_cnn"]], tn=r[F["t_node_cnn"]], sup=r[F["supervisor_district"]],
            nhood=S[r[F["nhood"]]], pts=pts, len=length))
    return segs, node_streets


def norm_words(text):
    text = text.lower().replace("’", "'").replace("'", "").replace(".", " ")
    text = re.sub(r"(twenty|thirty|forty)[\s-]+", r"\1", text)
    words = re.findall(r"[a-z0-9]+", text)
    out = []
    for w in words:
        w = ORD_WORDS.get(w, w)
        w = re.sub(r"^0+(?=\d)", "", w)
        out.append(w)
    return out


def split_name(name_words):
    """-> (base words tuple, suffix or None)"""
    if name_words and name_words[-1] in SUFFIXES:
        return tuple(name_words[:-1]), SUFFIXES[name_words[-1]]
    return tuple(name_words), None


PREFIXES = {"st": "saint", "mt": "mount", "ft": "fort", "pt": "point"}


def base_key(words):
    """numbers become ordinals so "18" matches "18th"; "St", "Mt", "Ft" and "Pt" at the start mean Saint,
    Mount, Fort and Point"""
    out = []
    for i, w in enumerate(words):
        if re.fullmatch(r"\d+", w):
            w = ordinal(int(w))
        if i == 0 and len(words) > 1:
            w = PREFIXES.get(w, w)
        out.append(w)
    return " ".join(out)


class Streets:
    def __init__(self, segs, node_streets):
        self.segs = segs
        self.node_streets = node_streets
        self.by_street = defaultdict(list)
        self.node_xy = {}
        for s in segs:
            self.by_street[s["street"]].append(s)
            self.node_xy.setdefault(s["fn"], s["pts"][0]); self.node_xy.setdefault(s["tn"], s["pts"][-1])
        self.by_base = defaultdict(set)      # "sanchez" -> {"SANCHEZ ST"}
        self.suffix_of = {}
        for name in self.by_street:
            base, suf = split_name(norm_words(name))
            key = base_key(base)
            self.by_base[key].add(name)
            self.by_base[key.replace(" ", "")].add(name)    # "ofarrell", "mission bay"
            if base[:1] == ("the",) and len(base) > 1:     # "Embarcadero" is The Embarcadero
                self.by_base[base_key(base[1:])].add(name)
            self.suffix_of[name] = suf
        self.bases = list(self.by_base)
        self._snap_nodes()

    def _snap_nodes(self, meters=15):
        """The city data sometimes uses two intersection CNNs a few meters apart where one street crosses
        another (e.g. 15th St at Harrison). Treat ends that close together as the same point so a street
        doesn't look broken when we walk along it."""
        cell = 0.0003
        grid = defaultdict(list)
        for n, (x, y) in self.node_xy.items():
            grid[(int(x / cell), int(y / cell))].append(n)
        parent = {n: n for n in self.node_xy}
        def find(n):
            while parent[n] != n:
                parent[n] = parent[parent[n]]; n = parent[n]
            return n
        for (gx, gy), nodes in grid.items():
            near = [m for dx in (-1, 0, 1) for dy in (-1, 0, 1) for m in grid.get((gx + dx, gy + dy), ())]
            for n in nodes:
                x, y = self.node_xy[n]
                for m in near:
                    if m != n:
                        mx, my = self.node_xy[m]
                        if math.hypot((mx - x) * 88000, (my - y) * 111320) <= meters:
                            parent[find(m)] = find(n)
        self.snap = {n: find(n) for n in parent}

    # -- names
    def candidates(self, words, cutoff=0.86):
        """street names a phrase could mean -> (set, fuzzy_note)"""
        base, suf = split_name(words)
        if not base:
            return set(), None
        key = base_key(base)
        hits = set(self.by_base.get(key, ())) | set(self.by_base.get(key.replace(" ", ""), ()))
        note = None
        if not hits and len(key) >= 4 and not re.fullmatch(r"\d+(st|nd|rd|th)", key):
            close = self.close_bases(key, cutoff)
            if close:
                hits = set(self.by_base[close[0]])
                note = f'read "{" ".join(base)}" as "{close[0]}"'
        if suf and len(hits) > 1:
            same = {h for h in hits if self.suffix_of[h] == suf}
            hits = same or hits
        return hits, note

    def close_bases(self, key, cutoff):
        """difflib.get_close_matches(key, self.bases, n=1), sped up and with the same answer: a name can
        only score 2 x shorter / (both lengths) or less, so names too long or short to reach the cutoff
        are skipped, and each spelling is looked up once."""
        memo = self.__dict__.setdefault("_close", {})
        if (key, cutoff) not in memo:
            if not hasattr(self, "_by_len"):
                self._by_len = defaultdict(list)
                for b in self.bases:
                    self._by_len[len(b)].append(b)
            n = len(key)
            pool = [b for m, bs in self._by_len.items() if 2 * min(n, m) / (n + m) >= cutoff for b in bs]
            memo[(key, cutoff)] = difflib.get_close_matches(key, pool, n=1, cutoff=cutoff)
        return memo[(key, cutoff)]

    def cross_names(self, street, near=True):
        """every street that meets `street`, with the intersection nodes where it does. Uses the city's
        intersection list, because a segment's f_st/t_st names only one of the streets at a node.
        With `near`, also the corners people name that don't quite exist (NEAR_CORNERS)."""
        out = defaultdict(set)
        for s in self.by_street[street]:
            out[s["f"]].add(s["fn"]); out[s["t"]].add(s["tn"])
            for n in (s["fn"], s["tn"]):
                for other in self.node_streets.get(n, ()):
                    if other != street:
                        out[other].add(n)
        if near:
            for a, b, via, _ in NEAR_CORNERS:
                if street == a and b not in out and out.get(via):
                    out[b] = set(out[via])                       # Market "at The Embarcadero" is Market & Steuart
                elif street == b and a not in out:
                    corner = self.cross_names(a, near=False).get(via)
                    if corner:                                   # and The Embarcadero's end nearest that corner
                        cx, cy = self.node_xy[min(corner)]
                        mine = {n for s in self.by_street[b] for n in (s["fn"], s["tn"])}
                        best = min(mine, key=lambda n: (self.node_xy[n][0] - cx) ** 2 + (self.node_xy[n][1] - cy) ** 2, default=None)
                        if best is not None and math.hypot((self.node_xy[best][0] - cx) * 88000, (self.node_xy[best][1] - cy) * 111320) < 250:
                            out[a] = {best}
        return out

    def match_cross(self, street, text):
        name, note = self._match_cross(street, text)
        for a, b, via, why in NEAR_CORNERS:
            if name and {street, name} == {a, b}:
                note = why
        return name, note

    def _match_cross(self, street, text):
        """resolve a cross-street phrase against the streets that actually cross `street`"""
        names = self.cross_names(street)
        if re.search(r"dead ?end|\bend\b|cul.de.sac", text):
            ends = [n for n in names if n.startswith("END")]
            if ends:
                return ends[0], None
        words = [w for w in norm_words(text) if w not in ("the", "of", "and", "on", "street", "streets")] or norm_words(text)
        base, suf = split_name(words)
        key = base_key(base)
        if not key:
            return None, None
        table = {}
        for n in names:
            b, sf = split_name(norm_words(n))
            table.setdefault(base_key(b), []).append(n)
            table.setdefault(base_key(b).replace(" ", ""), []).append(n)
        if key in table:
            opts = table[key]
            if suf and len(opts) > 1:
                opts = [o for o in opts if self.suffix_of.get(o) == suf] or opts
            return opts[0], None
        close = difflib.get_close_matches(key, list(table), n=1, cutoff=0.8)
        if close:
            return table[close[0]][0], f'read cross street "{text.strip()}" as "{close[0]}"'
        # "18th Ave" style phrase that includes extra words: try each word window
        for n in range(len(base), 0, -1):
            for i in range(len(base) - n + 1):
                k = base_key(base[i:i + n])
                if k in table:
                    return table[k][0], None
        return None, None

    # -- graph
    def dijkstra(self, segs, sources):
        sn = lambda n: self.snap.get(n, n)
        adj = defaultdict(list)
        for s in segs:
            adj[sn(s["fn"])].append((sn(s["tn"]), s["len"])); adj[sn(s["tn"])].append((sn(s["fn"]), s["len"]))
        sources = {sn(n) for n in sources}
        dist = {n: 0.0 for n in sources}
        pq = [(0.0, n) for n in sources]
        while pq:
            d, n = heapq.heappop(pq)
            if d > dist.get(n, math.inf): continue
            for m, w in adj[n]:
                if d + w < dist.get(m, math.inf):
                    dist[m] = d + w; heapq.heappush(pq, (d + w, m))
        return dist

    def between(self, street, a, b):
        segs = self.by_street[street]
        names = self.cross_names(street)
        sn = lambda n: self.snap.get(n, n)
        A, B = {sn(n) for n in names.get(a, set())}, {sn(n) for n in names.get(b, set())}
        dA, dB = self.dijkstra(segs, A), self.dijkstra(segs, B)
        D = min((dA[n] for n in B if n in dA), default=math.inf)
        if D == math.inf:
            return self.between_by_position(street, a, b)
        tol = D * 1.3 + 25
        # a block past either end isn't between them: both of its ends have to be no farther from each cross
        # street than the cross streets are from each other (the 1.3x leeway is for split roadways, and on a
        # long stretch it was big enough to take in the block beyond each end)
        inside = lambda n: dA.get(sn(n), math.inf) <= D + 30 and dB.get(sn(n), math.inf) <= D + 30
        out = [s for s in segs if inside(s["fn"]) and inside(s["tn"])
               and min(dA.get(sn(s["fn"]), math.inf) + s["len"] + dB.get(sn(s["tn"]), math.inf),
                       dA.get(sn(s["tn"]), math.inf) + s["len"] + dB.get(sn(s["fn"]), math.inf)) <= tol]
        return out, D

    def between_by_position(self, street, a, b):
        """Fallback when the street has gaps (e.g. 15th St doesn't run between Florida and Alabama), so
        there's no continuous path: take the street's segments that lie along the line between the two
        cross streets."""
        names = self.cross_names(street)
        A = [self.node_xy[n] for n in names.get(a, ()) if n in self.node_xy]
        B = [self.node_xy[n] for n in names.get(b, ()) if n in self.node_xy]
        if not A or not B:
            return [], math.inf
        m = lambda p, q: math.hypot((q[0] - p[0]) * 88000, (q[1] - p[1]) * 111320)
        pa, pb = min(((p, q) for p in A for q in B), key=lambda pq: m(*pq))
        L = m(pa, pb)
        if L < 1:
            return [], math.inf
        ax, ay = pa[0] * 88000, pa[1] * 111320
        ux, uy = (pb[0] * 88000 - ax) / L, (pb[1] * 111320 - ay) / L
        out = []
        for s in self.by_street[street]:
            mid = s["pts"][len(s["pts"]) // 2] if len(s["pts"]) > 2 else ((s["pts"][0][0] + s["pts"][-1][0]) / 2, (s["pts"][0][1] + s["pts"][-1][1]) / 2)
            dx, dy = mid[0] * 88000 - ax, mid[1] * 111320 - ay
            t = dx * ux + dy * uy
            perp = abs(dx * uy - dy * ux)
            if -5 <= t <= L + 5 and perp <= max(40, 0.08 * L):
                out.append(s)
        return (out, L * 1.5) if out else ([], math.inf)

    def in_block(self, street, block):
        lo, hi = block, block + 99
        out = []
        for s in self.by_street[street]:
            for a, b in (s["lf"], s["rt"]):
                if a > 0 and b > 0 and min(a, b) <= hi and max(a, b) >= lo:
                    out.append(s); break
        return out

    def at_address(self, street, num):
        out = []
        for s in self.by_street[street]:
            for a, b in (s["lf"], s["rt"]):
                if a > 0 and b > 0 and min(a, b) <= num <= max(a, b) and (a % 2 == num % 2 or b % 2 == num % 2):
                    out.append(s); break
        return out

    def intersection(self, a, b):
        for x, y, via, _ in NEAR_CORNERS:     # either way round, the corner they mean (Market & Steuart)
            if {a, b} == {x, y} and not self.cross_names(x, near=False).get(y):
                return set(self.cross_names(x, near=False).get(via, set()))
        return set(self.cross_names(a).get(b, set()))


# Corners people name that don't exist on the street grid, and the corner they mean: (street, the street it
# "meets", the street it really meets there, the note). Tracked in issue #92.
NEAR_CORNERS = [
    ("MARKET ST", "THE EMBARCADERO", "STEUART ST", "Market St doesn't reach The Embarcadero; used Market & Steuart (or the Embarcadero corner nearest it)"),
]


# ---------------------------------------------------------------- parsing
CONNECT = r"(?:and|&|to|through|thru|-|/)"
CONNECT_TIGHT = r"\s*(?:&|/|-)\s*|\s+(?:and|to|through|thru)\s+"      # "17th/18th", "Clipper & 26th", "Noe and Castro"
NAME = r"[a-z0-9' .\-]+?"


def clean(text):
    t = (text or "").replace("\\n", "\n").replace("’", "'")
    # drop asides that aren't locations: "(main event)", "(it's a one block long street)", "(to the South)"
    t = re.sub(r"\((?:\s*(?:there is|it'?s|aka|main event|to the|in the)\b)[^)]*\)?", " ", t, flags=re.I)
    t = re.sub(r",?\s*san francisco(?:,?\s*(?:ca|california))?(?:\s*\d{5})?|,?\s*\bsf\b,?\s*(?:ca)?\s*\d{5}", " ", t, flags=re.I)
    t = re.sub(r"cross streets? (?:are|is|of)?:?", " between ", t, flags=re.I)
    t = t.replace("(", ", ").replace(")", ", ")
    t = re.sub(r"\bbtwn\b|\bb/w\b|\bin between\b", "between", t, flags=re.I)
    # the neighborhood isn't the street: "in the Sunset", "Sunset District", "the Outer Sunset" and Sunset Dunes
    # aren't Sunset Blvd ("Irving and Sunset" still is)
    t = re.sub(r"\b(?:(?:the|inner|outer|central)\s+)+sunset\b(?!\s+(?:blvd|boulevard|bl)\b)(?:\s+district)?|\bsunset\s+(?:district|dunes)\b", " ", t, flags=re.I)
    t = re.sub(r"\bblk\b", "block", t, flags=re.I)
    # how many blocks something takes ("3-block set up", "a 4-block party") isn't a street; "2100-block of" is
    t = re.sub(r"\b(?:\d{1,2}|one|two|three|four|five|six)[- ]blocks?\b(?!\s+of\b)", " ", t, flags=re.I)
    t = re.sub(r"\b(\d{3,5})-(blocks?\s+of)\b", r"\1 \2", t, flags=re.I)   # "2100-block of" reads as "2100 block of"
    return t


def street_phrase(st, text):
    """find a street name inside a phrase: longest word window that names a real street, nearest the end"""
    words = [w for w in norm_words(text)]
    stop = {"on", "the", "of", "block", "blocks", "in", "front", "at", "also", "and", "a", "we", "are",
            "repeating", "both", "north", "south", "east", "west", "side", "sf"}
    places = {"park", "plaza", "center", "playground", "garden", "square", "commons"}
    # dates aren't streets: "March" isn't a misspelled Arch St (an exact street name still counts), and nor are
    # everyday words close to a street's name: a "ride" isn't Ridge Ct, a "walk" isn't Wall Pl
    when = {"january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
            "november", "december", "monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday",
            "ride", "rides", "riding", "rider", "riders", "bike", "bikes", "biking", "walk", "walks", "walking", "route",
            "parade", "parades", "procession", "marching", "event", "events", "see", "description", "meet", "venue", "venues", "stage", "stages"}
    best = None
    for n in range(min(5, len(words)), 0, -1):
        for i in range(len(words) - n, -1, -1):
            win = words[i:i + n]
            directional = win[0] in ("north", "south", "east", "west")
            if len(win) == 1 and (win[0] in stop or win[0] in SUFFIXES or win[0] in places):
                continue
            hits, note = st.candidates(win)
            if note and any(x in when for x in win):
                continue
            # a window starting with a filler word ("front", "on") only counts if it's exactly a street name
            # ("Front St", "South Van Ness Ave"), never as a fuzzy guess
            if win[0] in stop and not directional and (note or not hits):
                continue
            if win[0] in stop and not (hits and not note):
                continue
            if hits:
                score = (0 if note else 1, n, i)
                if best is None or score > best[0]:
                    best = (score, hits, note, " ".join(win))
        if best and best[0][0] == 1:
            break
    return (best[1], best[2], best[3]) if best else (set(), None, None)


def result(method, segs, confidence, street, text, a="", b="", notes=()):
    r = dict(method=method, segs=segs, confidence=confidence, street=street, text=text.strip(" ,.;"),
             from_street=a, to_street=b, notes=[n for n in notes if n])
    if method == "intersection":
        for x, y, via, why in NEAR_CORNERS:       # "Market & Embarcadero" is the corner of Market and Steuart
            if {street, a} == {x, y}:
                r.update(street=x, from_street=via, confidence="medium" if confidence == "high" else confidence)
                if why not in r["notes"]:
                    r["notes"].append(why)
    return r


def try_between(st, main_txt, a_txt, b_txt, text, block=None, tail=""):
    streets, note, _ = street_phrase(st, main_txt)
    if not streets:
        return None

    def best_pair(pairs):
        best = None
        for street in streets:
            for at, bt in pairs:
                a, na = st.match_cross(street, at)
                b, nb = st.match_cross(street, bt)
                if not a or not b or a == b:
                    continue
                if b.startswith("END"):     # "to the dead end": use whichever end is reachable
                    b_opts = [n for n in st.cross_names(street) if n.startswith("END")] or [b]
                else:
                    b_opts = [b]
                for b2 in b_opts:
                    segs, D = st.between(street, a, b2)
                    if segs and (best is None or D < best[0]):
                        best = (D, street, a, b2, segs, [note, na, nb])
        return best

    best = best_pair([(a_txt, b_txt)])
    if not best and tail:
        # "Ford St between 17th/18th, Sanchez and Noe": try every pair of names that follow "between"
        pieces = [p.strip() for p in re.split(r"[,/&;]|\band\b|\bto\b", tail) if p.strip()][:6]
        pairs = [(pieces[i], pieces[j]) for i in range(len(pieces)) for j in range(i + 1, len(pieces))]
        best = best_pair(pairs)
        if best:
            best[5].append("picked the cross streets out of several names")
    if not best and block is not None:
        for street in streets:
            segs = st.in_block(street, block)
            if segs:
                return result("block", segs, "medium", street, text, notes=[note, "cross streets didn't match; used block number"])
    if not best:
        # only one cross street found: list the blocks touching it
        for street in streets:
            for t_ in (a_txt, b_txt):
                c, nc = st.match_cross(street, t_)
                if c and not c.startswith("END"):
                    other = b_txt if t_ is a_txt else a_txt
                    segs = [s for s in st.by_street[street] if s["fn"] in st.cross_names(street)[c] or s["tn"] in st.cross_names(street)[c]]
                    if segs:
                        return result("between", segs, "low", street, text, c, "",
                                      [note, nc, f'couldn\'t find "{other.strip()}" at {street}; listed the blocks touching {c}'])
        # couldn't find both cross streets; fall back to a block number or say why
        street = sorted(streets)[0]
        if block is not None:
            segs = st.in_block(street, block)
            if segs:
                return result("block", segs, "medium", street, text, notes=[note, "cross streets didn't match; used block number"])
        return result("between", [], "none", street, text,
                      notes=[note, f'couldn\'t find "{a_txt.strip()}" and "{b_txt.strip()}" as cross streets of {street}'])
    D, street, a, b, segs, notes = best
    conf = "high" if not any(notes) else "medium"
    if block is not None:
        blk = st.in_block(street, block)
        if blk and not ({s["cnn"] for s in blk} & {s["cnn"] for s in segs}):
            conf = "low"; notes.append(f"block {block} doesn't match the cross streets; used cross streets")
    # a long stretch gets a look, but it's often what was asked for (a street closure, a festival): only
    # very long ones (over 5 km) are low
    km = sum(s["len"] for s in segs) / 1000
    if len(segs) > 12 or km > 0.8:
        if km > 5:
            conf = "low"
        elif conf == "high":
            conf = "medium"
        notes.append(f"long stretch: {km:.1f} km, {len(segs)} segments")
    return result("between", segs, conf, street, text, a, b, notes)


def at_list(st, low, raw):
    """Corners listed with '@' that share one street, often run together when a sheet drops the line breaks:
    "Grant Ave@California St Grant Ave@Sacramento St ... Grant Ave@Pacific Ave" -> Grant from the first cross
    street to the last."""
    toks = [re.sub(r"[\s,;]+", " ", t).strip() for t in low.split("@")]
    if len(toks) < 4:
        return None
    for k in (3, 2, 1):
        main = " ".join(toks[0].split()[-k:])
        mid = toks[1:-1]
        if len(main) < 3 or not all(t.endswith(" " + main) for t in mid):
            continue
        streets, note, _ = street_phrase(st, main)
        crosses = [t[: -len(main)].strip() for t in mid] + [toks[-1]]
        for street in sorted(streets or ()):
            hits = [st.match_cross(street, c) for c in crosses]
            ok = [h for h in hits if h[0]]
            if len(ok) < max(2, len(crosses) - 1):
                continue
            segs, D = st.between(street, ok[0][0], ok[-1][0])
            if not segs:
                continue
            missed = [c for c, h in zip(crosses, hits) if not h[0]]
            notes = [note, f"read {len(crosses)} corners on {street} as one stretch, {ok[0][0]} to {ok[-1][0]}",
                     *[h[1] for h in ok if h[1]], *([f"no corner found for: {', '.join(missed)}"] if missed else [])]
            return [result("corners", segs, "medium" if not missed else "low", street, raw, ok[0][0], ok[-1][0], notes)]
    return None


def loose_ends(st, low, used):
    """Comma-separated pieces the between pass didn't take that still name a street and one cross street:
    "Bayview on Lane to Oakdale" -> the corner where the street reaches it, marked low (only one end is named)."""
    out = []
    for m in re.finditer(r"[^,;\n]+", low):
        if any(m.start() < e and s < m.end() for s, e in used):
            continue
        piece = m.group(0)
        # "Bayview on Lane to Oakdale": the street is after "on" (Bayview is the neighborhood, and a street too)
        body = re.split(r"\bon\s+", piece.strip())[-1]
        q = re.search(r"(?:^|\bthen\s+)(?P<main>[a-z0-9' .\-]+?)\s+(?:to|until|up to)\s+(?P<b>[a-z0-9' .\-]+?)(?=\s+(?:and|then|with)\b|$)", body)
        if not q:
            continue
        streets, note, _ = street_phrase(st, q.group("main"))
        if not streets:      # "on Lane": a street whose name is also a suffix
            streets, note, _ = street_phrase(st, q.group("main") + " st")
        for a in sorted(streets or ()):
            b, nb = st.match_cross(a, q.group("b"))
            nodes = st.intersection(a, b) if b else None
            if nodes:
                segs = [s for s in st.by_street[a] + st.by_street[b] if s["fn"] in nodes or s["tn"] in nodes]
                r = result("intersection", segs, "low", a, piece, b, "",
                           [note, nb, f"only one end named: {a} up to {b}; check where it starts"])
                r["nodes"] = sorted(nodes)
                out.append(r)
                break
    return out


def parse(st, raw):
    text = clean(raw)
    low = text.lower()
    found = []
    if low.count("@") >= 3:
        r = at_list(st, low, raw)
        if r:
            return r

    # 1. "<street> between A and B" (also "from A to B", "A to B" after a comma), any number of times
    pat = re.compile(
        r"(?:(\d+)\s*(?:-\s*\d+\s*)?block\s+(?:of\s+)?)?(?P<main>[a-z0-9' .,\-]{2,60}?)\s*,?\s*(?:\(\s*)?"
        r"(?:between|from)\s+(?P<a>[a-z0-9' .\-]{2,40}?)(?:" + CONNECT_TIGHT + r")(?P<b>[a-z0-9' .\-]{2,40}?)"
        r"(?=\s*(?:[,.;()\n]|$|\s(?:and|also|in|on|with|for|streets?|avenues?)\b))", re.I)
    used = []
    for m in pat.finditer(low):
        block = int(m.group(1)) // 100 * 100 if m.group(1) else None
        main = m.group("main")
        mb = re.search(r"(\d+)\s*(?:-\s*\d+\s*)?block\s+(?:of\s+)?(.*)$", main)   # "2600 block of filbert"
        if mb:
            block, main = int(mb.group(1)) // 100 * 100, mb.group(2)
        parts = [p for p in re.split(r"[,;]", main) if p.strip()]
        if len(parts) > 1 and re.fullmatch(r"\s*\d+\s*block\s*", parts[-1]):   # "taylor street, 2200 block, between ..."
            block = int(re.search(r"\d+", parts[-1]).group()) // 100 * 100
            parts = parts[:-1]
        main = parts[-1] if parts else main
        mb2 = re.search(r"(\d+)\s*block", main)
        if mb2:
            block = int(mb2.group(1)) // 100 * 100
            main = re.sub(r"\d+\s*block", " ", main)
        tail = low[m.start("a"):m.end("b") + 60]
        # a street part that ran across commas ("..., excelsior on mission from silver to geneva") starts this
        # match at its last piece, so the text before it is left for the other passes
        cut = m.start("main") + (m.group("main").rfind(",") + 1 if not block and "," in m.group("main") else 0)
        r = try_between(st, main, m.group("a"), m.group("b"), low[cut:m.end()], block, tail=re.split(r"[.;\n(]", tail)[0])
        if (not r or not r["segs"]) and not block:
            # the street was named earlier: "along Leland Avenue in Visitacion Valley. The site will span about
            # three blocks, from Bayshore Boulevard to Peabody Street"
            off = max(0, m.start() - 400)
            for ml in reversed(list(re.finditer(r"\b(?:along|on)\s+([a-z0-9' .\-]{3,40}?)(?=\s+(?:in|at|near|between|from|for|and|which|that|where)\b|[,.;(\n]|$)",
                                                low[off:m.start("main") + len(main)]))):
                c2 = off + ml.start()
                r2 = try_between(st, ml.group(1), m.group("a"), m.group("b"), low[c2:m.end()], tail=re.split(r"[.;\n(]", tail)[0])
                if r2 and r2["segs"]:
                    r, cut = r2, c2
                    r["notes"].append(f"street from \"{ml.group(0).strip()}\" earlier in the text")
                    break
        if r:
            found.append(r); used.append((cut, m.end()))
    # "Grant Ave, Broadway to California" / "Java Street (Masonic and Buena Vista Ave West)"
    if not found:
        for m in re.finditer(r"(?P<main>[a-z0-9' .\-]{2,40}?)\s*[,(]\s*(?P<a>[a-z0-9' .\-]{2,40}?)\s+" + CONNECT +
                             r"\s+(?P<b>[a-z0-9' .\-]{2,40}?)(?=\s*(?:[,.;)\n]|$|\s(?:and|also)\b))", low):
            r = try_between(st, m.group("main"), m.group("a"), m.group("b"), m.group(0))
            if r and r["segs"]:
                found.append(r); used.append(m.span())
    # "Between 18 - 24 on Shotwell"
    if not found:
        m = re.search(r"between\s+(?P<a>[a-z0-9 ]+?)\s*" + CONNECT + r"\s*(?P<b>[a-z0-9 ]+?)\s+on\s+(?P<main>[a-z0-9' .\-]+)", low)
        if m:
            r = try_between(st, m.group("main"), m.group("a"), m.group("b"), m.group(0))
            if r: found.append(r)
    if re.search(r"\bsuch as\b|\be\.?g\.?\b", low) and not found:
        return [result("none", [], "none", "", raw[:80], notes=["lists several streets or places; needs a person to read it"])]
    good = [r for r in found if r["segs"]]
    if good:
        extra = loose_ends(st, low, used)
        return sorted(good + extra, key=lambda r: low.find(r["text"].lower()))
    failed_between = found          # reported only if nothing else works

    # 2. block numbers: "100 block of Winfield", "600 - 700 block of Shotwell", "400 and 500 blocks of X"
    m = re.search(r"(\d+)\s*(?:(?:-|&|and|to)\s*(\d+)\s*)?blocks?(?!\s*part)\s*(?:of\s+)?(?P<main>[a-z0-9' .\-]+)", low) \
        or re.search(r"(?P<main>[a-z][a-z0-9' .\-]+?)\s*\(?\s*(\d+)\s+block", low)
    if m:
        nums = [int(g) for g in m.groups()[:2] if g and g.isdigit()] if m.re.pattern.startswith("(\\d") else [int(m.group(2))]
        main = re.split(r"\bbeginning\b|\bwith\b|\bwhich\b|\bbetween\b|\band\b|,|\.\s|\badjacent\b|\bon\b(?! [a-z]+ st)", m.group("main"))[0]
        streets, note, _ = street_phrase(st, main)
        if streets:
            street = sorted(streets, key=lambda n: -len(st.by_street[n]))[0]
            blocks = sorted({n // 100 * 100 for n in nums})
            if len(blocks) == 2 and blocks[1] - blocks[0] > 100:
                blocks = list(range(blocks[0], blocks[1] + 1, 100))
            segs = [s for b in blocks for s in st.in_block(street, b)]
            if segs:
                conf = "medium" if not note else "low"
                extra = [] if len(streets) == 1 else [f"street name could also be {', '.join(sorted(streets - {street}))}"]
                return [result("block", segs, conf, street, m.group(0), notes=[note, *extra])]
            return [result("block", [], "none", street, m.group(0), notes=[note, f"no addresses in block(s) {blocks} on {street}"])]

    # 3. street address: "300 Otsego Ave", "In front of 12 Ord Ct.", "1600-1700 on 43rd Ave"
    m = re.search(r"\b(\d{1,5})(?:\s*-\s*(\d{1,5}))?\s+(?:on\s+)?(?P<main>(?:\d+(?:st|nd|rd|th)\b|[a-z])[a-z0-9' .\-]*)", low)
    if m:
        main_a = re.split(r",|\(|\bsan francisco\b|\bbetween\b", m.group("main"))[0]
        streets, note, win = street_phrase(st, main_a)
        lead = norm_words(main_a)
        if streets and win and " ".join(lead).find(win) > len(lead[0]) + 1 if lead else False:
            streets = set()          # "10 block parties on slow streets such as Lyon": street isn't next to the number
        if streets:
            nums = [int(m.group(1))] + ([int(m.group(2))] if m.group(2) else [])
            for street in sorted(streets, key=lambda n: -len(st.by_street[n])):
                if len(nums) == 2:
                    segs = [s for b in range(nums[0] // 100 * 100, nums[1] // 100 * 100 + 1, 100) for s in st.in_block(street, b)]
                else:
                    segs = st.at_address(street, nums[0])
                if segs:
                    n0 = nums[0]
                    notes = [note]
                    if len(nums) == 1 and n0 % 100 == 0:
                        notes.append(f"{n0} may mean the {n0} block")
                    if re.search(r"\b(?:park|plaza|playground|center|centre)\b", low):
                        notes.append("mentions a park or place; the address is used")
                    return [result("address", segs, "medium" if not note else "low", street, m.group(0), notes=notes)]

    # 4. intersections: "Haight and Masonic", "3rd St. & Thornton", "Ada Alley @ Ofarrell", "Fulton & Lyon & McAllister"
    parts = [p for p in re.split(r"\s*(?:&|@|/|\band\b|\bintersection of\b|,)\s*", low) if p.strip()]
    named = []
    for p in parts:
        streets, note, _ = street_phrase(st, p)
        if streets:
            named.append((streets, note, p))
    if len(named) >= 2:
        # three streets where the middle one runs between the other two = a block
        if len(named) == 3:
            for i in range(3):
                others = [named[j] for j in range(3) if j != i]
                for street in named[i][0]:
                    r = try_between(st, street.lower(), others[0][2], others[1][2], raw)
                    # a real block between the other two (not a fallback), and short, so a neighborhood name
                    # like "Bayview" can't stretch it across half the city
                    if r and r["segs"] and r["to_street"] and len(r["segs"]) <= 3:
                        r["notes"].append("read three street names as a block between two cross streets")
                        return [r]
        pairs = [(named[i], named[j]) for i in range(len(named)) for j in range(i + 1, len(named))]
        for (a_set, na, _), (b_set, nb, _) in pairs:
          for a in sorted(a_set):
            for b in sorted(b_set):
                nodes = st.intersection(a, b)
                if nodes:
                    # the intersection itself is the match; blocks touching it go in nearby_cnns
                    segs = [s for s in st.by_street[a] + st.by_street[b] if s["fn"] in nodes or s["tn"] in nodes]
                    notes = [na, nb]
                    conf = "high" if len(nodes) == 1 and not (na or nb) else "medium"
                    if len(nodes) > 1:
                        notes.append(f"these streets meet at {len(nodes)} intersections; all listed")
                    if len(named) > 2:
                        conf = "low"; notes.append("more than two streets named")
                    r = result("intersection", segs, conf, a, raw, b, "", notes)
                    r["nodes"] = sorted(nodes)
                    return [r]

    # 4b. one street found and one not ("Hayes & Octavai"): look for the other among the streets that
    # actually cross it, which allows a looser spelling than a search of the whole city
    if len(named) == 1 and len(parts) == 2 and "between" not in low:
        streets, na, p0 = named[0]
        other = parts[1] if parts[0] == p0 else parts[0]
        junk = re.search(r"\b(?:start|end|block|county|line|ramp)\b|:", other)
        for a in ([] if junk else sorted(streets)):
            b, nb = st.match_cross(a, other)
            nodes = st.intersection(a, b) if b else None
            if nodes:
                segs = [s for s in st.by_street[a] + st.by_street[b] if s["fn"] in nodes or s["tn"] in nodes]
                notes = [na, nb]
                if len(nodes) > 1:
                    notes.append(f"these streets meet at {len(nodes)} intersections; all listed")
                r = result("intersection", segs, "medium", a, raw, b, "", notes)
                r["nodes"] = sorted(nodes)
                return [r]

    # 5. just a street name: "Coventry Court", "Rossi Avenue!", "LARCH", or a street at the start of a longer note
    place = re.search(r"\b(?:park|plaza|playground|center|centre|wharf|warf|commons|rec)\b", low)
    first = re.split(r"[.;,!(]|\bit is\b|\bwhere\b|\bwhich\b", low)[0]
    words = norm_words(first)
    if 0 < len(words) <= 5:
        streets, note, _ = street_phrase(st, first)
        if streets and place and (note or not any(w in SUFFIXES and w not in ("plaza", "plz") for w in words)):
            streets = set()          # "Martin Luther King Park", "Gambier Plaza": a place, not a street
        if streets:
            street = sorted(streets, key=lambda n: len(st.by_street[n]))[0]
            segs = st.by_street[street]
            notes = [note]
            if len(streets) > 1:
                notes.append(f"could also be {', '.join(sorted(streets - {street}))}")
            if place:
                notes.append("mentions a park or place; check the street")
            if len(segs) <= 2:
                conf = "medium" if not note and not place else "low"
                return [result("street_only", segs, conf, street, raw, notes=notes + ["short street; whole street used"])]
            return [result("street_only", segs if len(segs) <= 6 else [], "low" if len(segs) <= 6 else "none", street, raw,
                           notes=notes + [f"only a street name; {street} has {len(segs)} blocks, which one?"])]

    if failed_between:
        return failed_between
    # 6. one street named with its suffix somewhere in a longer note ("Feb and June are planned for Irving street,
    # though ..."): say which street, so Fix opens on it, but leave the block to a person
    named = set()
    for m in re.finditer(r"\b((?:[a-z0-9']+\s+){0,2}?[a-z0-9']+)\s+(?:street|avenue|boulevard|blvd)\b", low):
        found, note, _ = street_phrase(st, m.group(0))
        named |= set(found or ())
    if len(named) == 1 and not place:
        street = next(iter(named))
        segs = st.by_street[street]
        return [result("street_only", [], "none", street, raw, notes=[f"only a street name; {street} has {len(segs)} blocks, which one?"])]
    reason = "no street, block, or address found"
    if place:
        reason = "names a park or place, not a street block"
    elif len(low) > 200:
        reason = "long description; needs a person to read it"
    return [result("none", [], "none", "", raw[:80], notes=[reason])]


# ---------------------------------------------------------------- output
def ranges(s):
    out = []
    for a, b in sorted((s["lf"], s["rt"]), key=lambda r: (min(r) % 2, min(r))):
        if a or b:
            out.append(f"{min(a, b)}-{max(a, b)}")
    return ", ".join(out)


def wkt(segs):
    lines = ["(" + ", ".join(f"{x:.5f} {y:.5f}" for x, y in s["pts"]) + ")" for s in segs]
    if not lines:
        return ""
    return "LINESTRING " + lines[0] if len(lines) == 1 else "MULTILINESTRING (" + ", ".join(lines) + ")"


def point_wkt(pts):
    if not pts:
        return ""
    if len(pts) == 1:
        return f"POINT ({pts[0][0]:.5f} {pts[0][1]:.5f})"
    return "MULTIPOINT (" + ", ".join(f"({x:.5f} {y:.5f})" for x, y in pts) + ")"


def from_columns(street, cross, cross2=""):
    """Street names already split into columns -> a description parse() reads: "Hayes & Octavia" for one cross
    street, "Sansome between Bush and Sutter" for two (in the cross column, or cross and cross2)."""
    street, cross, cross2 = ((v or "").strip() for v in (street, cross, cross2))
    if not street:
        return cross
    crosses = [c for c in ([cross, cross2] if cross2 else re.split(r"\s*(?:&|/|,|\band\b|\bto\b)\s*", cross, flags=re.I)) if c.strip()]
    if len(crosses) >= 2:
        return f"{street} between {crosses[0]} and {crosses[1]}"
    return f"{street} & {crosses[0]}" if crosses else street


OUT_FIELDS = ["source_row", "part", "parts", "matched_text", "type", "cnn", "nearby_cnns", "street", "from_street",
              "to_street", "address_low", "address_high", "address_ranges", "supervisor_district", "nhood", "wkt",
              "confidence", "method", "notes", "long"]

# A long string of blocks rather than one place, in the "long" column for every part of the row: "ride" (a bike
# ride or walk), "parade" (a parade, procession or march) or "open street" (a long block party like Sunday
# Streets). Only clear wording counts; Matcher's buttons set or clear it by hand.
RIDE = re.compile(r"\b(?:bike|bicycle|cycling|cyclists?)\s+(?:ride|rides|tour|parade|procession|loop|caravan)\b"
                  r"|\b(?:group|community|family|kids'?|slow|social)\s+(?:bike\s+)?rides?\b|\bride\s+(?:through|across|around)\b"
                  r"|\bcritical mass\b|\bbike\s+train\b", re.I)
# A bike parade is a ride. "March" alone is too often the month, so it needs a word that makes it a march.
PARADE = re.compile(r"\bparades?\b|\bprocessions?\b|\bsecond[- ]line\b|\blantern\s+walk\b"
                    r"|\b(?:protest|peace|unity|pride|solidarity|community)\s+march(?:es)?\b|\bmarch(?:es|ing)?\s+(?:down|along|up|through|from)\b", re.I)


OPEN_STREET = re.compile(r"\bsunday\s+streets\b|\bopen\s+streets?\b|\bcar[- ]free\s+(?:streets?|days?|sundays?)\b|\bplay\s+streets?\b", re.I)
LONG_KINDS = ("ride", "parade", "open street")


def long_kind(text):
    """"ride", "parade", "open street" or "" for a description."""
    for kind, pat in (("ride", RIDE), ("parade", PARADE), ("open street", OPEN_STREET)):
        if pat.search(text or ""):
            return kind
    return ""


def describer(column="Block you want to party on", street=None, cross=None, cross2=None):
    """row -> the description to match: one free-text column, or street and cross street columns."""
    if street:
        return lambda row: from_columns(row.get(street), row.get(cross), row.get(cross2) if cross2 else "")
    return lambda row: row.get(column, "") or ""


def match_text(st, text):
    """One description -> its results (a row naming two blocks gives two). Never raises."""
    try:
        results = parse(st, text)
        kind = long_kind(text)
        for r in results:
            r["long"] = kind
        cap = "low" if len(text) > 400 else "medium" if len(text) > 250 else None
        for r in results:
            if cap and r["confidence"] in ("high", "medium") and r["confidence"] != cap and (cap == "low" or r["confidence"] == "high"):
                r["confidence"] = cap
                r["notes"].append("long description; check this is the main location")
        return results
    except Exception as e:     # never lose a row
        return [result("none", [], "none", "", text[:80], notes=[f"error: {e}"])]


def output_fields(st, r):
    """A result -> the output columns it fills (all of OUT_FIELDS but source_row, part and parts)."""
    segs = sorted({s["cnn"]: s for s in r["segs"]}.values(), key=lambda s: s["cnn"])
    nodes = r.get("nodes", [])
    nums = [n for s in segs for n in (*s["lf"], *s["rt"]) if n > 0]
    if r["from_street"]:
        f_st, t_st = r["from_street"], r["to_street"]
    else:
        f_st, t_st = (segs[0]["f"], segs[0]["t"]) if len(segs) == 1 else ("", "")
    return {
        "matched_text": r["text"],
        "type": "intersection" if nodes else ("block" if segs else ""),
        "cnn": ";".join(str(n) for n in nodes) if nodes else ";".join(str(s["cnn"]) for s in segs),
        "nearby_cnns": ";".join(str(s["cnn"]) for s in segs) if nodes else "",
        "street": r["street"],
        "from_street": f_st, "to_street": t_st,
        "address_low": min(nums) if nums else "", "address_high": max(nums) if nums else "",
        "address_ranges": "; ".join(ranges(s) for s in segs),
        "supervisor_district": ";".join(sorted({str(s["sup"]) for s in segs if s["sup"]})),
        "nhood": ";".join(sorted({s["nhood"] for s in segs if s["nhood"]})),
        "wkt": point_wkt([st.node_xy[n] for n in nodes if n in st.node_xy]) if nodes else wkt(segs),
        "confidence": r["confidence"], "method": r["method"],
        "notes": "; ".join(r["notes"]), "long": r.get("long", "")}


def match_rows(st, rows, describe, start=1):
    """Stream rows through the matcher: yields (row number, row, [output columns per location found]),
    one input row at a time, so a caller can write or show results as they come. `start` numbers
    the first row, for callers that send a long file in batches."""
    for i, row in enumerate(rows, start):
        results = match_text(st, describe(row))
        yield i, row, [{"source_row": i, "part": p, "parts": len(results), **output_fields(st, r)}
                       for p, r in enumerate(results, 1)]


def manual(st, cnns=(), nodes=(), text=""):
    """Output columns for a location picked by hand (Matcher's "pick on map"): blocks by CNN, or intersections."""
    by_cnn = {s["cnn"]: s for s in st.segs}
    segs = [by_cnn[c] for c in cnns if c in by_cnn]
    if nodes:
        segs = [s for s in st.segs if s["fn"] in nodes or s["tn"] in nodes]
    names = sorted({n for x in nodes for n in st.node_streets.get(x, ())})
    street = segs[0]["street"] if cnns and segs else (names[0] if names else "")
    r = result("manual", segs, "high", street, text, notes=["picked on the map"])
    if nodes:
        r["nodes"] = list(nodes)
        r["from_street"], r["to_street"] = " & ".join(names[1:]), ""
    return output_fields(st, r)


PAIR_SPLIT = re.compile(r"\s*(?:&|/|@|\band\b|\bat\b|\bto\b|,)\s*", re.I)


def is_street(st, text):
    """Is this whole value one street's name ("Hayes", "16th St", "Divisdero")?"""
    if not re.search(r"[a-z]", text, re.I):       # "15" alone is a number, not 15th Avenue
        return False
    words = norm_words(text)
    return 0 < len(words) <= 5 and bool(st.candidates(words)[0])


def column_report(st, rows, columns, sample=80):
    """What each column looks like, from its first `sample` filled values: the share that are one street name
    (`street`), two street names ("Bush and Sutter", `pair`), and a location the matcher finds with high or
    medium confidence (`place`, from a smaller sample)."""
    report = {}
    for c in columns:
        vals = [v for v in (str(r.get(c, "") or "").strip() for r in rows) if v][:sample]
        if not vals:
            report[c] = dict(filled=0, street=0, pair=0, place=0)
            continue
        street = sum(is_street(st, v) for v in vals) / len(vals)
        pair = sum(len(ps) == 2 and all(is_street(st, x) for x in ps)
                   for ps in ([x for x in PAIR_SPLIT.split(v) if x.strip()] for v in vals)) / len(vals)
        # a place is a block, intersection or address found with some confidence; a lone street name
        # ("near school" finding School Alley) doesn't count. Short values count against it, so a notes
        # column of "busy", "red zone", "near BART" isn't taken for locations.
        place = 0
        texty = [v for v in vals if re.search(r"[a-z]", v, re.I) and len(v) > 4]
        long_vals = texty[:40]
        if long_vals and street < 0.6:
            hits = sum(any((r["segs"] or r.get("nodes")) and r["confidence"] in ("high", "medium") and r.get("method") != "street_only"
                           for r in match_text(st, v)) for v in long_vals)
            place = hits / len(long_vals) * len(texty) / len(vals)
        report[c] = dict(filled=len(vals), street=round(street, 2), pair=round(pair, 2), place=round(place, 2))
    return report


def suggest_columns(st, rows, columns, sample=80):
    """Recommend how to match a table: {"mode": "columns", "street", "cross", "cross2"} when the street and
    cross street are in separate columns, else {"mode": "column", "column"}; plus the column_report."""
    rep = column_report(st, rows, columns, sample)
    order = {c: i for i, c in enumerate(columns)}
    best = lambda cs, key: max(cs, key=lambda c: (key(rep[c]), -order[c])) if cs else None
    streets = [c for c in columns if rep[c]["street"] >= 0.6]
    crossish = [c for c in columns if rep[c]["street"] + rep[c]["pair"] >= 0.6]
    out = dict(report=rep, mode="column", column=None, street=None, cross=None, cross2=None)
    street = best(streets, lambda r: r["street"])
    cross = best([c for c in crossish if c != street], lambda r: r["street"] + r["pair"])
    if street and cross:
        # the street column comes first in most tables ("Street, Cross"); keep the left one as the street
        if order[cross] < order[street] and rep[cross]["pair"] == 0:
            street, cross = cross, street
        cross2 = best([c for c in streets if c not in (street, cross)], lambda r: r["street"])
        out.update(mode="columns", street=street, cross=cross, cross2=cross2)
    places = [c for c in columns if rep[c]["place"] >= 0.3]
    out["column"] = best(places, lambda r: r["place"])
    if out["mode"] == "column" and not out["column"]:
        out["column"] = best([c for c in columns if rep[c]["filled"]], lambda r: r["place"] + r["pair"])
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("csv")
    ap.add_argument("--column", default="Block you want to party on")
    ap.add_argument("--data", default=os.path.join(ROOT, "data", "streets.json"))
    ap.add_argument("--street", help="column with the street name, when streets are in separate columns")
    ap.add_argument("--cross", help="column with the cross street (or two: \"Bush and Sutter\")")
    ap.add_argument("--cross2", help="column with a second cross street, for a block between two")
    ap.add_argument("--out")
    ap.add_argument("--suggest", action="store_true", help="look through the columns, say which hold streets or locations, and stop")
    a = ap.parse_args()
    if bool(a.street) != bool(a.cross):
        sys.exit("--street and --cross go together")
    st = Streets(*load(a.data))
    src = open(a.csv, newline="", encoding="utf-8-sig")
    reader = csv.DictReader(src)
    fields = reader.fieldnames or []
    if a.suggest:
        g = suggest_columns(st, list(reader), fields)
        for c in fields:
            r = g["report"][c]
            print(f"  {c[:30]:30}  filled {r['filled']:>3}  street names {r['street']:>4.0%}  two streets {r['pair']:>4.0%}  locations {r['place']:>4.0%}")
        if g["mode"] == "columns":
            print(f'suggest: --street "{g["street"]}" --cross "{g["cross"]}"' + (f' --cross2 "{g["cross2"]}"' if g["cross2"] else ""))
        print(f'suggest: --column "{g["column"]}"' if g["column"] else "no column looks like locations")
        return
    need = [c for c in (a.street, a.cross, a.cross2) if c] if a.street else [a.column]
    for c in need:
        if fields and c not in fields:
            sys.exit(f'column "{c}" not found; columns are: {fields}')
    out_path = a.out or re.sub(r"\.csv$", "", a.csv) + "_matched.csv"
    counts, n_rows = defaultdict(int), 0
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields + OUT_FIELDS)
        w.writeheader()
        for i, row, outs in match_rows(st, reader, describer(a.column, a.street, a.cross, a.cross2)):
            n_rows = i
            for o in outs:
                w.writerow({**row, **o})
                counts[o["confidence"]] += 1
    print(f"wrote {out_path}: {n_rows} input rows -> {sum(counts.values())} locations "
          + ", ".join(f"{k} {counts[k]}" for k in ("high", "medium", "low", "none")))


if __name__ == "__main__":
    main()
