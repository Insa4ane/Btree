# Disk-based B-tree

A B-tree of configurable degree `d` that lives entirely in **two binary files**, written in C++17. Every operation reports exactly how many disk accesses (page and record reads and writes) it cost, and the project ships with an experiment and a PDF report generator that measure how those costs scale with the number of records and with `d`.

It is a small, self-contained implementation of the data structure behind most database indexes, useful for seeing how an on-disk index really behaves: how nodes map to pages, how a tree grows and shrinks, and how freed space is reused.

## Features

- **Insert, search, update, delete** on a B-tree stored on disk
- **Compensation (key redistribution) before splitting** on insert, and before merging on delete, which keeps nodes fuller and the tree smaller
- **Space reuse:** freed index pages and freed record slots go on free lists and are reused before the files grow
- **Cost counters:** every command prints the number of page/record reads and writes it performed
- **Inspection commands:** print the tree structure, print records in key order, dump both files including their free lists
- **Interactive mode and batch mode** (commands read from a file)
- **Built-in experiment** and a script that turns its results into a PDF report with charts

## Build

Requires `g++` with C++17 support and `make`.

```sh
make              # builds ./btree with degree d = 2
make D=5          # builds with degree d = 5 (a compile-time constant)
make clean
```

The degree is a compile-time constant (`-DBTREE_D=k`), so each degree is a separate build. A non-root node holds `d` to `2d` keys, and the root holds `1` to `2d`.

## Usage

```sh
./btree
```

The program starts with fresh, empty `index.bin` and `data.bin` every time it runs. Commands:

| Command | Meaning |
|---|---|
| `I key x y` | insert a record |
| `S key` | search for a record |
| `U key x y` | update the record's `x` and `y` |
| `D key` | delete a record |
| `P` | print the tree structure |
| `T` | print all records in ascending key order |
| `W` | dump the contents of both files, including free lists |
| `L file` | load records from a text file (one `key x y` per line) |
| `F file` | execute commands from a text file |
| `Z [file.csv]` | run the experiment and write results to CSV |
| `H` | help |
| `Q` | quit |

The program's messages are in Polish.

### Example session (d = 2)

```
> I 50 1 1
Wstawiono rekord 50
  odczyty stron: 0, zapisy stron: 2
> I 80 2 2
  odczyty stron: 1, zapisy stron: 2
> I 10 3 3
> I 20 4 4
> I 30 5 5
  odczyty stron: 1, zapisy stron: 4     <- the root overflowed and split
> I 15 6 6
  odczyty stron: 2, zapisy stron: 2
> P
[strona 2] 30
    [strona 0] 10 15 20
    [strona 1] 50 80
```

The counters show what each operation cost. For the split above: one read (the root) and four writes (left half, right half, new root, plus the record in `data.bin`).

## How it works

### Two files

```
index.bin   header {root, pageCount, freeListHead}
            page 0, page 1, ...      one fixed-size B-tree node per page
data.bin    header {slotCount, freeListHead}
            slot 0, slot 1, ...      one fixed-size record (key, x, y) per slot
```

A node stores keys, the **address of each record** (its slot number in `data.bin`) and the page numbers of its children. Records are kept out of the tree on purpose: nodes stay small, so each node holds many keys and the tree stays low, and records never move when nodes are split, merged or compensated, so their addresses stay valid.

- **Insert:** the record is appended to `data.bin` first (that gives its address), then `(key, address)` goes into the tree.
- **Search:** the tree is searched first, then the record is read at the address found.
- **Update:** finds the address in the tree and overwrites the record in `data.bin`. The index is only read. The key cannot be changed: to change a key, delete the record and insert a new one.

A page number is just a node's position in `index.bin`; it says nothing about where the node sits in the tree. That is determined by the child pointers.

### Insertion

At the node where the key belongs, in this order:

1. **Room in the node:** insert the key in place.
2. **Compensation:** if the node is full and is not the root, try the left sibling and then the right sibling. The keys of both nodes, the separator from the parent and the new key are pooled and split evenly, and the middle key replaces the separator in the parent. No new page is created and the parent's key count does not change.
3. **Split:** if neither sibling has room, the left half stays in the old page, the right half goes to a new page and the median key moves up to the parent. If the root splits, a new root is created, which is the only way the tree grows taller.

### Deletion

1. Find the key and free its record slot in `data.bin`.
2. A key in a leaf is removed directly. A key in an internal node is replaced by its successor (the smallest key of the right subtree, which always sits in a leaf), and that leaf is the node that is repaired.
3. If the node now has fewer than `d` keys: **compensate** with a sibling that has more than `d` keys (left first, then right), otherwise **merge** with a sibling and the separator from the parent, free the redundant page, and repair the parent in the same way.
4. If the root ends up with no keys, its only child becomes the new root, and the tree gets lower by one level.

The path from the root to the node is kept in memory with a *dirty* flag per node, so each changed node is written once at the end of the operation. Pages freed during the operation are never written back.

### Free lists

A freed page keeps the number of the next free page in its `parent` field, and a freed record slot keeps the next free slot in its `key` field. The header holds the head of each list. Freeing pushes onto the list and allocating pops from it, and only when the list is empty does the file grow. The files never shrink.

### Cost counters

Counters include index page accesses and record accesses in `data.bin`. File headers are kept in memory and written when the program exits, so they are not counted.

## Experiment and report

`Z` inserts, searches and deletes random unique keys for several data sizes (100 to 50,000 records, three repetitions each) and records the average reads and writes per operation, the number of pages and the page fill factor.

```sh
python3 generuj_sprawozdanie.py          # builds for several degrees, runs Z for each, makes charts
python3 generuj_sprawozdanie.py --d 2 4 8
```

This writes `sprawozdanie.pdf` (the report is in Polish). It needs `g++` on the path and `pip install matplotlib reportlab`.

To generate a random input file for `L`:

```sh
make data         # writes dane/dane.txt (1000 records with unique random keys)
```

## Project layout

```
main.cpp            command menu
Btree/              tree algorithms: insert, remove, compensation, merging
Pager/              index file: pages and the free page list
DataFile/           data file: record slots and the free slot list
Node/               one page of the tree
Record/             one record (key, x, y)
Experiment/         the Z experiment
generate_file/      random data generator
generuj_sprawozdanie.py   report generator
Makefile
```
