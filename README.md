# CS4348 Project 3

This project will manage a B-tree index stored in a file. The create command and
header reading are implemented so far. The B-tree operations and remaining
commands will be added in later sessions.

Run with Python 3; no extra packages are required:

```sh
python3 project3.py create test.idx
```

This creates a 512-byte file containing the magic number `4348PRJ3`, an empty
root ID of 0, and a next block ID of 1. Numeric fields use 8-byte big-endian
integers. If the file already exists, the command reports an error and leaves
it unchanged.

`DEVLOG.md` records the session plans, progress, and checks.

## Session plan

Each implementation session will have one planning commit before coding and one
post-coding commit with the changes and devlog reflection. The seven sessions are:

1. Create an empty index file and read its header (completed).
2. Read and write node blocks, including their IDs, keys, values, and child pointers.
3. Insert and search while the tree fits in one node.
4. Split nodes and handle insertion and search across multiple levels within the three-node memory limit.
5. Traverse the tree and implement print.
6. Load key/value pairs from CSV using the insertion code.
7. Extract to CSV and check all commands, error handling, and larger trees.
