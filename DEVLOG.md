## 11/30/2026 6:07 pm

From the project details, I have to create a command line program that manages an index file using a B-tree. The commands I have to create are create, insert, search, load, print, and extract.

The index file has to use 512-byte blocks, witth the header in block 0 and each node in its own block. The numbers stored in the file need to be 8-byte integers in big-endian order. The B-tree has a minimum degree of 10, so each node can hold up 19 key/value pairs and 20 child pointers. One important restriction that I have to know is that the program cannot keep more than three nodes in memory at once, so I need to plan reading and writing individual blocks rather than loading the whole tree into memory.

Next session, I'll work on the create command to make an empty index file, check its header, and make sure it does not overwrite an existing file.

## 11/30/2026 6:36 pm

I added the create command in project3.py and a function to read the header back. Creating an index writes one 512-byte block with the magic number 4348PRJ3, root ID 0, and next block ID 1. The numeric fields use the 8-byte big-endian integers and the file is opened in exclusive creation mode so an existing file stays unchanged. The program also reports errors for incorrect arguments and file paths.

I iniitally forgot about validating a file by its header so I made sure to do that when I was looking through the code. That was the biggest problem I had here for this session.

Next session, I'll work on reading and writing a node and its fields as a 512-byte block.

## 11/30/2026 8:11 pm

Now that the empty index file and reading its header are done, I'll work on reading and writing individual nodes. For this to work, each node needs its block ID, parent ID, number of key/value pairs, 19 key slots, 19 value slots, and 20 child pointers to be functional. I'll store these fields in the required order using the 8-byte big-endian integers and pad remaining space so the node takes up exactly 512 bytes.

Additionally, I'll use the block ID multiplied by 512 to find where a node belongs in the file. One thing I need to be careful about is keeping block 0 reserved for the header so writing a node doesn't overwrite. Like I said before, I'll work with individual node blocks rather than getting the entire tree in memory.

## 11/30/2026 10:26 pm

I added node class with the block ID, parent ID, number of key/value pairs, and fixed slots for keys, values, and child pointers. The read_node and write_node functions use the block ID to find the node's position in the file and each node stores its fields as 8-byte big-endian integers and fills the unused space with zero padding so the block stays 512 bytes.

Also, writing a new node appends it and updates the next block ID in the header while rewriting an existing node keeps that ID the same since it does not add another block in our tree. Block 0 stays reserved for the header like we need, and the functions reject invalid node fields, incomplete node blocks, and attempts to skip blocks when adding a node to deal with problematic input.

I didn't run into problems really but making sure the code worked on logic worked was the hard part because I kept forgetting the area for which I was storing data.

FOr the next session, I'll work on inserting and searching for key/value pairs while the tree fits in one node.

## 12/06/2026 10:00 pm

Now that the reading/writing node blocks are done, I'm going to work on the insert and search commands. For the first insertion, I would have to create the root node and save its block ID in the header. After that, I'll insert keys in sorted order and move their values with them so that each key still has the right value. I'll use the node functions from the last session to save the changes to the file.

For searching, I'll read from the root node and look through its used key slots. If the key we want is found, the program would have to print its key/value pair or report an error. We might not always find the key so I have to account for invalid data.

## 12/06/2026 10:41 pm

I added the insert and search commands for a tree that fits in one node; the first insertion creates the root node and saves its block ID in the header and later insertions keep the keys sorted by moving the keys and values together before saving the node back to the file. The search reads the root and prints the matching key/value pair if found or reports an error when the key is not found to handle the invalid part.

One thing I neded to account for was keeping each value with its key when making room for a new pair. I also made sure the search uses the key count instead of all 19 slots. Right now, duplicate keys are rejected and a full node says that splitting is needed before we can add another pair.

In the next session, I'll work on splitting full nodes and updating insertion and search to handle a tree that has multiple levels.

## 12/07/2026 5:26 pm

In this session, I'm going to be working on splitting full nodes so that the tree can keep growing past the 19 pairs. To do that, I'll move the middle key/value pair into the parent and leave nine pairs in each of the two child nodes. If the root is full, I'll have to create a new root and update its ID in the header to keep trck. I'll also move the child pointers with the split and update the parents ids of any children that change parents

When we insert, I'll split full nodes before going through them so there is room for the new pair we are adding. With search, we'll follow the child pointer for key's range until it finds the key or reaches leaf. That should properlly take care of what we need to do in this session.

## 12/07/2026 6:53 pm

Splitting works so we're not capped at 19. The split moves the middle key/value pair into the parent and leaves nine pairs on each side (balance). When the root fills up, the program will now create a new root and saves its ID in the header. Before we insert, we will split full children before going down and search follows child pointers through the different levels to find a key.

I found that updating the moved children's parent ids needed me to do a separate step because the parent and the two halves already use all three nodes allowed in memory. To do that, I saved those nodes and released them before reading moved children to update their parent ids.

Next session, I'll work on traversing the tree and adding the print command to display all the key/value pairs in order.

## 12/08/2026 11:32 am

For print to work, I'll visit each child subtree before printing the key that comes after it, including the last child after the node's final key. This should include the pairs stored in the internal nodes as well as the leaves. This would allow me to get everything and not skip data.

I'll hae to keep track of block ids and positions rather than holding all the nodes along the path in memory. Before I go to a child, I'll release the current node and read it again when needed so the traversal stays within the three-node limit that we have. I'll also have to handle cases like when the tree is empty, not modify anything, etc.

## 12/08/2026 11:50 am

I added the print command and a traversal function that visits each child subtree before its following key/value pair; it also visits the final child after node's last pair so the output includes the data from internal nodes and leaves in correct order. Each pair is also printed as key and value on its own line. An empty tree would print nothing, and the index is opened only for reading without any changes.

In the traversal, it releases the current node before going into a child and reads it again when needed. This keeps the earlier node objects out of memory while still remembering where to continue the traversal. The function calls itself for each child and prints each pair directly instead of collecting the whole tree's output first.

Next session, I'll work on loading key/value pairs from a CSV file using the insertion code.

## 12/08/2026 2:02 pm

For this sesssion, I'll add the load command so that the program can read key/value pairs from the csv file and insert them into an existing index. Each row should contain two fields to use which is a key and a value. I'll convert both into unsigned 8-byte integers like we are storing and use the existing insert function. The rest of the logic involving sorting, splitting, and duplicate handling should stay the same.

I'll process one row at a time instead of loading the whole CSV into memory. To handle problems, I'll have the code return errors if file is missing, index invalid, or a row has incorrect data. If I find that a row can't be inserted, I'll also stop and report which row caused the problem. I'll keep the previous successful rows stay in the tree

## 12/08/2026 2:25 pm

I added the load command using Python's csv module to read one record at a time and each record needs a key/value, which get converted to ints and passed to the existing insert method. The rest of the logic like I said earlier still stays the same.

The function validates the index before reading the CSV even if the CSV is empty and if a record has the wrong fields, invalid numbers, etc loading stops and reports the CSV line that caused the problem. The previous good lines still stay in the tree.

Next session, I'll work on extracting the pairs to a CSV file and finishing the remaining project details.

## 12/08/2026 2:28 pm

In this session, I'll add the extract command to save every key/value pair from the index to a CSV file (basically opposite of what we did previously). I'll have to use the traversal order from print so that the pairs stay sorted. I'll make sure to write one pair at a time without loading entire tree in memory. The output file should be new so an existing file stays unchanged.

Aside from that, the rest of the work left is to just make sure everything still works with each other without breaking and extract handles the logic between the methods.

## 12/08/2026 2:53 pm

I used the same logic that I said above and didn't really run into any issues here. This was mostly because the previous code was already working and all I had to do was read/traverse.

The output file is opened in exclusive creation mode so that an existing file cannot be overwritten and The index stays open only for reading. The command also reports errors for a missing or invalid index and problems creating the output file. With this, the original session plan I had should be finished and the project should work normally.
