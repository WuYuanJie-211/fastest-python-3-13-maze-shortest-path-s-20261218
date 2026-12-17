"""Shortest path through grid mazes.

Reads one test file holding one or more mazes (separated by a blank line).
Each maze is a rectangle of '#', '.', 'S' and 'E'.  For every maze the
program writes the number of moves in a shortest S-to-E path, or -1 when
E cannot be reached, one answer per line in file order.

The search runs from both ends at once, one level at a time, always
expanding the smaller frontier.  The maze is padded with a wall border,
so a move off the edge needs no bounds test: the padded index lands on
a wall.  Cell states live in one bytearray (0 open, 1 wall, 2 reached
from S, 3 reached from E).  The first time an expanding frontier steps
onto a cell the other side has reached, the two depths sum to the
shortest distance: before that expansion no cell was reached by both
sides, so every S-E path is longer than the two depths added, and the
touching step exhibits a path of exactly the two depths plus one.

Frontiers start as lists of cell numbers, which suit corridors and
perfect mazes where only a few cells are reached per level.  Once a
frontier grows wide, list expansion pays per cell while the level count
still has far to run, so the search switches to bitboards: one Python
integer per side holds every reached cell as a bit, and a level is four
shifts and a few ANDs over the whole grid at C speed.  The switch is
one-way; a frontier that reached the threshold belongs to a maze wide
enough that bitboard levels stay cheaper than per-cell work.  The
meeting rule is unchanged: the first level whose new bits overlap the
other side's reached bits closes the shortest path, and its length is
the two depths added.
"""

import os
import sys

# '#' -> 1 (wall); every other byte -> 0 (open).
_TO_STATE = bytes([0] * 35 + [1] + [0] * 220)
# Translate tables that render a grid or state bytearray as '0'/'1' text,
# so int(text[::-1], 2) yields a bitboard whose bit i is cell i.
_TO_OPEN_BITS = bytes([49] * 35 + [48] + [49] * 220)  # '#' -> '0', else '1'
_TO_A_BITS = bytes([48, 48, 49] + [48] * 253)  # state 2 -> '1'
_TO_B_BITS = bytes([48, 48, 48, 49] + [48] * 252)  # state 3 -> '1'

# Switch a maze to bitboards once a frontier reaches this many cells.
_BITBOARD_FRONTIER = 256
_BITBOARD_MIN_CELLS = 8000


def _bits_from_cells(cells, ncells):
    buf = bytearray((ncells + 7) // 8)
    for cell in cells:
        buf[cell >> 3] |= 1 << (cell & 7)
    return int.from_bytes(buf, "little")


def _solve_bitboards(grid, state, front_a, front_b, depth_a, depth_b, stride):
    open_mask = int(grid.translate(_TO_OPEN_BITS)[::-1], 2)
    state_bytes = bytes(state)
    vis_a = int(state_bytes.translate(_TO_A_BITS)[::-1], 2)
    vis_b = int(state_bytes.translate(_TO_B_BITS)[::-1], 2)
    bits_a = _bits_from_cells(front_a, len(grid))
    bits_b = _bits_from_cells(front_b, len(grid))
    count_a = bits_a.bit_count()
    count_b = bits_b.bit_count()
    while True:
        if count_a <= count_b:
            bits_a = (
                (bits_a << 1) | (bits_a >> 1) | (bits_a << stride) | (bits_a >> stride)
            ) & open_mask & ~vis_a
            depth_a += 1
            if bits_a & vis_b:
                return depth_a + depth_b
            if not bits_a:
                return -1
            vis_a |= bits_a
            count_a = bits_a.bit_count()
        else:
            bits_b = (
                (bits_b << 1) | (bits_b >> 1) | (bits_b << stride) | (bits_b >> stride)
            ) & open_mask & ~vis_b
            depth_b += 1
            if bits_b & vis_a:
                return depth_a + depth_b
            if not bits_b:
                return -1
            vis_b |= bits_b
            count_b = bits_b.bit_count()


def solve_maze(rows):
    """Shortest S-to-E move count for one maze given as a list of bytes."""
    width = len(rows[0])
    stride = width + 2
    border = b"#" * stride
    grid = border + b"".join([b"#" + row + b"#" for row in rows]) + border
    state = bytearray(grid.translate(_TO_STATE))
    start = grid.find(b"S")
    exit_ = grid.find(b"E")
    state[start] = 2
    state[exit_] = 3

    front_a = [start]
    front_b = [exit_]
    depth_a = 0
    depth_b = 0
    while True:
        if len(front_a) <= len(front_b):
            depth_a += 1
            nxt = []
            append = nxt.append
            for cell in front_a:
                nb = cell - 1
                mark = state[nb]
                if mark == 0:
                    state[nb] = 2
                    append(nb)
                elif mark == 3:
                    return depth_a + depth_b
                nb = cell + 1
                mark = state[nb]
                if mark == 0:
                    state[nb] = 2
                    append(nb)
                elif mark == 3:
                    return depth_a + depth_b
                nb = cell - stride
                mark = state[nb]
                if mark == 0:
                    state[nb] = 2
                    append(nb)
                elif mark == 3:
                    return depth_a + depth_b
                nb = cell + stride
                mark = state[nb]
                if mark == 0:
                    state[nb] = 2
                    append(nb)
                elif mark == 3:
                    return depth_a + depth_b
            if not nxt:
                return -1
            front_a = nxt
            if len(nxt) >= _BITBOARD_FRONTIER and len(grid) >= _BITBOARD_MIN_CELLS:
                return _solve_bitboards(
                    grid, state, front_a, front_b, depth_a, depth_b, stride
                )
        else:
            depth_b += 1
            nxt = []
            append = nxt.append
            for cell in front_b:
                nb = cell - 1
                mark = state[nb]
                if mark == 0:
                    state[nb] = 3
                    append(nb)
                elif mark == 2:
                    return depth_a + depth_b
                nb = cell + 1
                mark = state[nb]
                if mark == 0:
                    state[nb] = 3
                    append(nb)
                elif mark == 2:
                    return depth_a + depth_b
                nb = cell - stride
                mark = state[nb]
                if mark == 0:
                    state[nb] = 3
                    append(nb)
                elif mark == 2:
                    return depth_a + depth_b
                nb = cell + stride
                mark = state[nb]
                if mark == 0:
                    state[nb] = 3
                    append(nb)
                elif mark == 2:
                    return depth_a + depth_b
            if not nxt:
                return -1
            front_b = nxt
            if len(nxt) >= _BITBOARD_FRONTIER and len(grid) >= _BITBOARD_MIN_CELLS:
                return _solve_bitboards(
                    grid, state, front_a, front_b, depth_a, depth_b, stride
                )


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
        rows = [row for row in block.split(b"\n") if row]
        if rows:
            answers.append(str(solve_maze(rows)))
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, name[:-3] + ".out"), "w") as fh:
        fh.write("\n".join(answers) + "\n")


if __name__ == "__main__":
    main()
