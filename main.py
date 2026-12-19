"""Shortest path through grid mazes.

Reads one test file holding one or more mazes (separated by a blank line).
Each maze is a rectangle of '#', '.', 'S' and 'E'.  For every maze the
program writes the number of moves in a shortest S-to-E path, or -1 when
E cannot be reached, one answer per line in file order.

The search runs from both ends at once, one level at a time, always
expanding the smaller frontier.  A maze block keeps its newline bytes:
with stride = width + 1 the newline at each row end is itself a wall
cell, and one padding row of walls above and below absorbs moves off
the top and bottom edges, so no move needs a bounds test.  Cell states
live in one bytearray (0 open, 1 wall, 2 reached from S, 3 reached
from E).  The first time an expanding frontier steps onto a cell the
other side has reached, the two depths sum to the shortest distance.

A one-cell frontier in a corridor walks cell by cell without building
level lists: while the cell has exactly one unreached neighbour the
walk steps to it (each step is one BFS level, so the meeting rule is
unchanged), and it hands back to level expansion at the first branch.
Once a frontier grows wide the search switches to bitboards: one
Python integer per side holds every reached cell as a bit, and a level
is four shifts and a few ANDs over the whole grid at C speed.  The
switch threshold grows with the grid, since a bitboard level costs in
proportion to the cell count while a list level costs in proportion to
the frontier.  The meeting rule is unchanged: the first level whose
new bits overlap the other side's reached bits closes the shortest
path, and its length is the two depths added.
"""

import os
import sys

# '#' and '\n' -> 1 (wall); every other byte -> 0 (open).
_TO_STATE = bytes([0] * 10 + [1] + [0] * 24 + [1] + [0] * 220)
# Translate tables that render a state bytearray as '0'/'1' text, so
# int(text[::-1], 2) yields a bitboard whose bit i is cell i.
_TO_OPEN = bytes([49, 48, 49, 49] + [48] * 252)  # state 0/2/3 -> '1'
_TO_A = bytes([48, 48, 49] + [48] * 253)  # state 2 -> '1'
_TO_B = bytes([48, 48, 48, 49] + [48] * 252)  # state 3 -> '1'

# Switch a maze to bitboards once a frontier reaches this many cells,
# scaled up for large grids (see the module docstring).
_BB_DIV = 700
_BB_MIN_CELLS = 4000


def _bits_from_cells(cells, ncells):
    buf = bytearray((ncells + 7) // 8)
    for cell in cells:
        buf[cell >> 3] |= 1 << (cell & 7)
    return int.from_bytes(buf, "little")


def _solve_bitboards(state, front_a, front_b, depth_a, depth_b, stride):
    sb = bytes(state)
    open_mask = int(sb.translate(_TO_OPEN)[::-1], 2)
    vis_a = int(sb.translate(_TO_A)[::-1], 2)
    vis_b = int(sb.translate(_TO_B)[::-1], 2)
    bits_a = _bits_from_cells(front_a, len(state))
    bits_b = _bits_from_cells(front_b, len(state))
    avail_a = open_mask & ~vis_a
    avail_b = open_mask & ~vis_b
    count_a = bits_a.bit_count()
    count_b = bits_b.bit_count()
    s = stride
    while True:
        if count_a <= count_b:
            bits_a = ((bits_a << 1) | (bits_a >> 1) | (bits_a << s) | (bits_a >> s)) & avail_a
            depth_a += 1
            if bits_a & vis_b:
                return depth_a + depth_b
            if not bits_a:
                return -1
            vis_a |= bits_a
            avail_a &= ~bits_a
            count_a = bits_a.bit_count()
        else:
            bits_b = ((bits_b << 1) | (bits_b >> 1) | (bits_b << s) | (bits_b >> s)) & avail_b
            depth_b += 1
            if bits_b & vis_a:
                return depth_a + depth_b
            if not bits_b:
                return -1
            vis_b |= bits_b
            avail_b &= ~bits_b
            count_b = bits_b.bit_count()


def solve_maze(block):
    """Shortest S-to-E move count for one maze given as raw bytes."""
    nl = block.find(b"\n")
    width = nl if nl >= 0 else len(block)
    stride = width + 1
    pad = b"\x01" * stride
    state = bytearray(pad + block.translate(_TO_STATE) + pad)
    start = block.find(b"S") + stride
    exit_ = block.find(b"E") + stride
    state[start] = 2
    state[exit_] = 3

    front_a = [start]
    front_b = [exit_]
    nxt_a = []
    nxt_b = []
    depth_a = 0
    depth_b = 0
    st = state
    s = stride
    bb_at = max(128, len(st) // _BB_DIV)
    while True:
        if len(front_a) <= len(front_b):
            if len(front_a) == 1:
                cell = front_a[0]
                while True:
                    cnt = 0
                    nxt1 = -1
                    nb = cell - 1
                    m = st[nb]
                    if m == 3:
                        return depth_a + 1 + depth_b
                    if m == 0:
                        cnt = 1
                        nxt1 = nb
                    nb = cell + 1
                    m = st[nb]
                    if m == 3:
                        return depth_a + 1 + depth_b
                    if m == 0:
                        cnt += 1
                        nxt1 = nb
                    nb = cell - s
                    m = st[nb]
                    if m == 3:
                        return depth_a + 1 + depth_b
                    if m == 0:
                        cnt += 1
                        nxt1 = nb
                    nb = cell + s
                    m = st[nb]
                    if m == 3:
                        return depth_a + 1 + depth_b
                    if m == 0:
                        cnt += 1
                        nxt1 = nb
                    if cnt == 0:
                        return -1
                    if cnt > 1:
                        break
                    st[nxt1] = 2
                    depth_a += 1
                    cell = nxt1
                front_a[0] = cell
            depth_a += 1
            nxt = nxt_a
            nxt.clear()
            append = nxt.append
            for cell in front_a:
                nb = cell - 1
                mark = st[nb]
                if mark == 0:
                    st[nb] = 2
                    append(nb)
                elif mark == 3:
                    return depth_a + depth_b
                nb = cell + 1
                mark = st[nb]
                if mark == 0:
                    st[nb] = 2
                    append(nb)
                elif mark == 3:
                    return depth_a + depth_b
                nb = cell - s
                mark = st[nb]
                if mark == 0:
                    st[nb] = 2
                    append(nb)
                elif mark == 3:
                    return depth_a + depth_b
                nb = cell + s
                mark = st[nb]
                if mark == 0:
                    st[nb] = 2
                    append(nb)
                elif mark == 3:
                    return depth_a + depth_b
            if not nxt:
                return -1
            front_a, nxt_a = nxt, front_a
            if len(front_a) >= bb_at and len(st) >= _BB_MIN_CELLS:
                return _solve_bitboards(st, front_a, front_b, depth_a, depth_b, s)
        else:
            if len(front_b) == 1:
                cell = front_b[0]
                while True:
                    cnt = 0
                    nxt1 = -1
                    nb = cell - 1
                    m = st[nb]
                    if m == 2:
                        return depth_a + depth_b + 1
                    if m == 0:
                        cnt = 1
                        nxt1 = nb
                    nb = cell + 1
                    m = st[nb]
                    if m == 2:
                        return depth_a + depth_b + 1
                    if m == 0:
                        cnt += 1
                        nxt1 = nb
                    nb = cell - s
                    m = st[nb]
                    if m == 2:
                        return depth_a + depth_b + 1
                    if m == 0:
                        cnt += 1
                        nxt1 = nb
                    nb = cell + s
                    m = st[nb]
                    if m == 2:
                        return depth_a + depth_b + 1
                    if m == 0:
                        cnt += 1
                        nxt1 = nb
                    if cnt == 0:
                        return -1
                    if cnt > 1:
                        break
                    st[nxt1] = 3
                    depth_b += 1
                    cell = nxt1
                front_b[0] = cell
            depth_b += 1
            nxt = nxt_b
            nxt.clear()
            append = nxt.append
            for cell in front_b:
                nb = cell - 1
                mark = st[nb]
                if mark == 0:
                    st[nb] = 3
                    append(nb)
                elif mark == 2:
                    return depth_a + depth_b
                nb = cell + 1
                mark = st[nb]
                if mark == 0:
                    st[nb] = 3
                    append(nb)
                elif mark == 2:
                    return depth_a + depth_b
                nb = cell - s
                mark = st[nb]
                if mark == 0:
                    st[nb] = 3
                    append(nb)
                elif mark == 2:
                    return depth_a + depth_b
                nb = cell + s
                mark = st[nb]
                if mark == 0:
                    st[nb] = 3
                    append(nb)
                elif mark == 2:
                    return depth_a + depth_b
            if not nxt:
                return -1
            front_b, nxt_b = nxt, front_b
            if len(front_b) >= bb_at and len(st) >= _BB_MIN_CELLS:
                return _solve_bitboards(st, front_a, front_b, depth_a, depth_b, s)


def main():
    in_dir = "/input"
    out_dir = "/output"
    if len(sys.argv) > 2:
        in_dir, out_dir = sys.argv[1], sys.argv[2]
    name = [n for n in os.listdir(in_dir) if n.endswith(".in")][0]
    with open(os.path.join(in_dir, name), "rb") as fh:
        data = fh.read()
    answers = []
    for block in data.split(b"\n\n"):
        if block.strip(b"\n"):
            answers.append(str(solve_maze(block)))
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, name[:-3] + ".out")
    with open(out_path, "w") as fh:
        fh.write("\n".join(answers) + "\n")
    try:
        os.chmod(out_path, 0o644)
    except OSError:
        pass


if __name__ == "__main__":
    main()
