# CS4348 Project 3

Run with Python 3; no extra packages are required:

```sh
python3 project3.py create test.idx
python3 project3.py insert test.idx 15 100
python3 project3.py search test.idx 15
python3 project3.py load test.idx input.csv
python3 project3.py print test.idx
python3 project3.py extract test.idx output.csv
```

For load,`input.csv` should contain one `key,value` pair per line with no headr.

## Session plan

Each implementation session will have one planning commit before coding and one
post-coding commit with the changes and devlog reflection. The seven sessions are:

1. Create an empty index file and read its header (completed).
2. Read and write node blocks, including their IDs, keys, values, and child pointers (completed).
3. Insert and search while the tree fits in one node (completed).
4. Split nodes and handle insertion and search across multiple levels within the three-node memory limit (completed).
5. Traverse the tree and implement print (completed).
6. Load key/value pairs from CSV using the insertion code (completed).
7. Extract to CSV and check all commands, error handling, and larger trees (completed).
