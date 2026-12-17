# Fastest Python 3.13 Maze Shortest-Path Solver

[![make.fun competition](https://make.fun/badge/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447)
[![rank](https://make.fun/badge/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447/WuYuanJie-211/fastest-python-3-13-maze-shortest-path-s-20261218/rank.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447)
[![reward](https://make.fun/badge/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447/WuYuanJie-211/fastest-python-3-13-maze-shortest-path-s-20261218/reward.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447)

Entry for the make.fun bounty "Fastest Python 3.13 Maze Shortest-Path
Solver".

## Task

Each test file holds one or more grid mazes separated by a blank line.
A maze is a rectangle of `#` (wall), `.` (open), `S` (start) and `E`
(exit). For every maze, `main.py` writes the number of moves in a
shortest path from S to E, or `-1` when E cannot be reached — one
answer per line, in file order. The program reads the single
`/input/<id>.in` file and writes `/output/<id>.out`.

## Approach

The search runs from both ends at once, one level at a time, always
expanding the smaller frontier. The maze is padded with a wall border,
so moves off the edge need no bounds tests. The first time an expanding
frontier steps onto a cell the other side has reached, the two depths
sum to the shortest distance.

Frontiers start as lists of cell numbers, which suit corridors and
perfect mazes. Once a frontier grows wide, the search switches to
bitboards: one Python integer per side holds every reached cell as a
bit, and a level is four shifts and a few ANDs over the whole grid at
C speed. The meeting rule is unchanged.

## Verification

- All three public examples reproduce the reference outputs exactly.
- 842 generated mazes (random walls at several densities, open grids,
  serpentines, perfect mazes, one-row and one-column grids, unreachable
  exits) match an independent deque-BFS reference, including runs with
  the bitboard path forced on.
- A read-only run as uid 65534 reproduces the practice reference.

Local timings against a plain deque BFS on generated large mazes
(solve time only, answers verified equal):

| Maze | This entry | Deque BFS |
| --- | ---: | ---: |
| Open 500x500 | 0.013 s | 0.360 s |
| Random 25% walls, 550x550 | 0.020 s | 0.610 s |
| Perfect maze 551x551 | 0.104 s | 0.399 s |
| Serpentine 400x800, 159,401-move path | 0.321 s | 0.968 s |
| No path (wall line), 500x500 | 0.119 s | 0.595 s |

## License

MIT
