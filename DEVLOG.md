## 11/30/2026 6:07 pm

From the project details, I have to create a command line program that manages an index file using a B-tree. The commands I have to create are create, insert, search, load, print, and extract.

The index file has to use 512-byte blocks, witth the header in block 0 and each node in its own block. The numbers stored in the file need to be 8-byte integers in big-endian order. The B-tree has a minimum degree of 10, so each node can hold up 19 key/value pairs and 20 child pointers. One important restriction that I have to know is that the program cannot keep more than three nodes in memory at once, so I need to plan reading and writing individual blocks rather than loading the whole tree into memory.

Next session, I'll work on the create command to make an empty index file, check its header, and make sure it does not overwrite an existing file.

## 11/30/2026 6:36 pm

I added the create command in project3.py and a function to read the header back. Creating an index writes one 512-byte block with the magic number 4348PRJ3, root ID 0, and next block ID 1. The numeric fields use the 8-byte big-endian integers and the file is opened in exclusive creation mode so an existing file stays unchanged. The program also reports errors for incorrect arguments and file paths.

I iniitally forgot about validating a file by its header so I made sure to do that when I was looking through the code. That was the biggest problem I had here for this session.

Next session, I'll work on reading and writing a node and its fields as a 512-byte block.

## 11/30/2026 8:11 pm

Now that the empty index file and reading its header are done, I'll work on reading and writing individual nodes. For this to work, each node needs its block ID, parent ID, number of key/value pairs, 19 key slots, 19 value slots, and 20 child pointers to be functional. I'll store these fields in the required order using the 8-byte big-endian integers and pad remaining space so the node takes up 512 bytes without being empty.

Additionally, I'll use the block ID multiplied by 512 to find where a node belongs in the file. One thing I need to be careful about is keeping block 0 reserved for the header so writing a node doesn't overwrite. Like I said before, I'll work with individual node blocks rather than getting the entire tree in memory.


