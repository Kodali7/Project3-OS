## 11/30/2026 6:07 pm

From the project details, I have to create a command line program that manages an index file using a B-tree. The commands I have to create are create, insert, search, load, print, and extract.

The index file has to use 512-byte blocks, witth the header in block 0 and each node in its own block. The numbers stored in the file need to be 8-byte integers in big-endian order. The B-tree has a minimum degree of 10, so each node can hold up 19 key/value pairs and 20 child pointers. One important restriction that I have to know is that the program cannot keep more than three nodes in memory at once, so I need to plan reading and writing individual blocks rather than loading the whole tree into memory.

Next session, I'll work on the create command to make an empty index file, check its header, and make sure it does not overwrite an existing file.


