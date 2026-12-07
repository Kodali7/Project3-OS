import argparse
import sys


BLOCK_SIZE = 512
MAGIC_NUMBER = b"4348PRJ3"
MAX_KEYS = 19
MAX_CHILDREN = 20
MAX_INTEGER = (1 << 64) - 1


class Node: # node details
    def __init__(self, block_id, parent_id=0):
        self.block_id = block_id
        self.parent_id = parent_id
        self.num_keys = 0
        # keep all the slots here even when the node is still empty
        self.keys = [0] * MAX_KEYS
        self.values = [0] * MAX_KEYS
        self.children = [0] * MAX_CHILDREN


def create_index(filename):
    root_id = 0
    next_block_id = 1
    header = (
        MAGIC_NUMBER
        + root_id.to_bytes(8, "big")
        + next_block_id.to_bytes(8, "big")
    )
    #fill rest of the block since the header doesnt use all 512 bytes
    header = header.ljust(BLOCK_SIZE, b"\x00")

    # use xb so we dont overwrite a file thats already there
    with open(filename, "xb") as index_file:
        index_file.write(header)


def read_header(index_file):
    index_file.seek(0)
    header = index_file.read(BLOCK_SIZE)
    if len(header) != BLOCK_SIZE or header[:8] != MAGIC_NUMBER:
        raise ValueError("Invalid index file header")

    #the first 8 bytes are the magic number,  then the two block ids
    root_id = int.from_bytes(header[8:16], "big")
    next_block_id = int.from_bytes(header[16:24], "big")
    if next_block_id < 1 or root_id >= next_block_id:
        raise ValueError("Invalid block IDs in index file header")

    return root_id, next_block_id


def validate_node(node):
    # catch bad fields before writing so we dont change the file
    if (len(node.keys) != MAX_KEYS or len(node.values) != MAX_KEYS
            or len(node.children) != MAX_CHILDREN):
        raise ValueError("Incorrect number of slots in node")

    numbers = [node.block_id, node.parent_id, node.num_keys]
    numbers += node.keys + node.values + node.children
    for number in numbers:
        if not isinstance(number, int) or not 0 <= number <= MAX_INTEGER:
            raise ValueError("Node fields must be unsigned 64-bit integers")

    if node.block_id == 0:
        raise ValueError("Block 0 is reserved for the header")
    if node.num_keys > MAX_KEYS:
        raise ValueError("A node cannot hold more than 19 key/value pairs")
    if node.parent_id == node.block_id:
        raise ValueError("A node cannot be its own parent")


def read_node(index_file, block_id):
    if not isinstance(block_id, int) or block_id < 1:
        raise ValueError("Node block ID must be a positive integer")
    _, next_block_id = read_header(index_file)
    if block_id >= next_block_id:
        raise ValueError("Node block has not been allocated")

    index_file.seek(block_id * BLOCK_SIZE)
    block = index_file.read(BLOCK_SIZE)
    if len(block) != BLOCK_SIZE:
        raise ValueError("Incomplete node block")

    # only the first 488 bytes hold fields, the rest is unued
    numbers = [int.from_bytes(block[offset:offset + 8], "big")
               for offset in range(0, 488, 8)]
    node = Node(numbers[0], numbers[1])
    node.num_keys = numbers[2]
    # put the keys, values and children back into their own lists
    node.keys = numbers[3:22]
    node.values = numbers[22:41]
    node.children = numbers[41:61]
    if node.block_id != block_id:
        raise ValueError("Stored node ID does not match its block")
    validate_node(node)
    return node


def write_node(index_file, node):
    validate_node(node)
    _, next_block_id = read_header(index_file)
    if node.block_id > next_block_id:
        raise ValueError("New nodes must be appended without skipping blocks")
    if node.block_id == next_block_id and next_block_id == MAX_INTEGER:
        raise ValueError("No more block IDs are available")

    # the file should end where the next free block starts
    index_file.seek(0, 2)
    if index_file.tell() != next_block_id * BLOCK_SIZE:
        raise ValueError("Index file size does not match its header")

    numbers = [node.block_id, node.parent_id, node.num_keys]
    numbers += node.keys + node.values + node.children
    block = b"".join(number.to_bytes(8, "big") for number in numbers)
    block = block.ljust(BLOCK_SIZE, b"\x00")
    # block 0 stays for the header, nodes start at block 1
    index_file.seek(node.block_id * BLOCK_SIZE)
    index_file.write(block)

    if node.block_id == next_block_id:
        # only move the next block id when we actually added a new node
        index_file.seek(16)
        index_file.write((next_block_id + 1).to_bytes(8, "big"))

def validate_unsigned(number):
    if not isinstance(number, int) or not 0<=number<=MAX_INTEGER:
        raise ValueError("Keys and values must be unsigned 64-bit integers")

def parse_unsigned(text):
    try:
        number = int(text)
        validate_unsigned(number)
    except ValueError as error:
        raise argparse.ArgumentTypeError("Expected an integer from 0 to 18446744073709551615") from error
    return number


def read_single_root(index_file):
    root_id, next_block_id = read_header(index_file)
    index_file.seek(0, 2)
    if index_file.tell() != next_block_id * BLOCK_SIZE:
        raise ValueError("Index file size does not match its header")

    if root_id == 0:
        if next_block_id != 1:
            raise ValueError("Empty index has allocated nodes but no root")
        return None

    # splitting comes later,so dont treat a bigger tree like one leaf
    if next_block_id != 2:
        raise ValueError("Only single-node trees are supported so far")
    node = read_node(index_file, root_id)
    if node.parent_id != 0 or node.num_keys == 0:
        raise ValueError("Invalid root node")
    if any(node.children):
        raise ValueError("Only single-node trees are supported so far")
    for position in range(1, node.num_keys):
        if node.keys[position - 1] >= node.keys[position]:
            raise ValueError("Root keys must be in increasing order")
    return node


def insert_index(filename, key, value):
    validate_unsigned(key)
    validate_unsigned(value)
    with open(filename, "r+b") as index_file:
        node = read_single_root(index_file)
        new_root = node is None
        if new_root:
            node = Node(1)

        position = 0
        while position < node.num_keys and node.keys[position] < key:
            position += 1
        if position < node.num_keys and node.keys[position] == key:
            raise ValueError(f"Key{key} already exists")
        if node.num_keys ==MAX_KEYS:
            raise ValueError("Node is full; node splitting is not implemented yet")

        # move both together so a key doesnt end up with someone elses value
        for slot in range(node.num_keys, position,-1):
            node.keys[slot] = node.keys[slot -1]
            node.values[slot] = node.values[slot- 1]
        node.keys[position] = key
        node.values[position] = value
        node.num_keys += 1
        write_node(index_file, node)

        if new_root:
            # save the rootid after node has been written
            index_file.seek(8)
            index_file.write(node.block_id.to_bytes(8,"big"))


def search_index(filename, key):
    validate_unsigned(key)
    with open(filename, "rb") as index_file:
        node = read_single_root(index_file)
        if node is not None:
            # unused slots are zeros too, only look at the actual pairs
            for position in range(node.num_keys):
                if node.keys[position] == key:
                    return key, node.values[position]
                if node.keys[position] > key:
                    break
    raise ValueError(f"Key {key} not found")


def main():
    parser = argparse.ArgumentParser(description="Manage a B-tree index file.")
    commands = parser.add_subparsers(dest="command", required=True)
    create_parser = commands.add_parser("create", help="Create an empty index file")
    create_parser.add_argument("filename", help="Name of the new index file")
    insert_parser = commands.add_parser("insert", help="Insert a key/value pair")
    insert_parser.add_argument("filename", help="Name of the index file")
    insert_parser.add_argument("key", type=parse_unsigned)
    insert_parser.add_argument("value", type=parse_unsigned)
    search_parser = commands.add_parser("search", help="Search for a key")
    search_parser.add_argument("filename", help="Name of the index file")
    search_parser.add_argument("key", type=parse_unsigned)
    args = parser.parse_args()

    try:
        if args.command == "create":
            create_index(args.filename)
            print(f"Created index file: {args.filename}")
        elif args.command =="insert":
            insert_index(args.filename, args.key, args.value)
            print(f"Inserted key/value pair: {args.key},{args.value}")
        elif args.command == "search":
            key, value = search_index(args.filename, args.key)
            print(f"{key},{value}")
    except (OSError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
