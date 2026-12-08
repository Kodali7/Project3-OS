import argparse
import csv
import sys


BLOCK_SIZE = 512
MAGIC_NUMBER = b"4348PRJ3"
MAX_KEYS = 19
MAX_CHILDREN = 20
MIN_DEGREE = 10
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


def check_index(index_file):
    root_id, next_block_id = read_header(index_file)
    index_file.seek(0, 2)
    if index_file.tell() != next_block_id * BLOCK_SIZE:
        raise ValueError("Index file size does not match its header")

    if root_id == 0:
        if next_block_id != 1:
            raise ValueError("Empty index has allocated nodes but no root")
    return root_id


def read_tree_node(index_file, block_id, parent_id):
    node = read_node(index_file, block_id)
    if node.parent_id != parent_id or node.num_keys == 0:
        raise ValueError("Invalid node parent or key count")
    if parent_id != 0 and node.num_keys < MIN_DEGREE - 1:
        raise ValueError("Non-root node has too few keys")
    for position in range(1, node.num_keys):
        if node.keys[position - 1] >= node.keys[position]:
            raise ValueError("Node keys must be in increasing order")
    if any(node.children):
        _, next_block_id = read_header(index_file)
        if any(child < 1 or child >= next_block_id or child == block_id
               for child in node.children[:node.num_keys + 1]):
            raise ValueError("Invalid child pointer")
        if any(node.children[node.num_keys + 1:]):
            raise ValueError("Unused child pointers must be zero")
    return node


def find_pair(index_file, root_id, key):
    block_id = root_id
    parent_id = 0
    while block_id != 0:
        node = read_tree_node(index_file, block_id, parent_id)
        position = 0
        while position < node.num_keys and node.keys[position] < key:
            position += 1
        if position < node.num_keys and node.keys[position] == key:
            return key, node.values[position]
        parent_id = block_id
        block_id = node.children[position]
        del node
    return None


def split_child(index_file, parent_id, position):
    parent = read_node(index_file, parent_id)
    left = read_node(index_file, parent.children[position])
    if parent.num_keys == MAX_KEYS or left.num_keys != MAX_KEYS:
        raise ValueError("Split needs a full child and room in its parent")

    _, next_block_id = read_header(index_file)
    right = Node(next_block_id, parent_id)
    middle = MIN_DEGREE-1
    middle_key = left.keys[middle]
    middle_value = left.values[middle]
    right.num_keys = middle

    right.keys[:middle] = left.keys[MIN_DEGREE:]
    right.values[:middle] = left.values[MIN_DEGREE:]
    right.children[:MIN_DEGREE] = left.children[MIN_DEGREE:]
    left.num_keys =middle
    left.parent_id =parent_id
    left.keys[middle:] = [0] * MIN_DEGREE
    left.values[middle:] = [0] *MIN_DEGREE
    left.children[MIN_DEGREE:] = [0] * MIN_DEGREE

    for slot in range(parent.num_keys, position, -1):
        parent.keys[slot] = parent.keys[slot - 1]
        parent.values[slot] = parent.values[slot - 1]
    for slot in range(parent.num_keys + 1, position + 1, -1):
        parent.children[slot] = parent.children[slot - 1]
    parent.keys[position] = middle_key
    parent.values[position] = middle_value
    parent.children[position + 1] = right.block_id
    parent.num_keys += 1

    write_node(index_file, right)
    write_node(index_file, left)
    write_node(index_file, parent)
    moved_children = [child_id for child_id in right.children if child_id != 0]
    right_id = right.block_id
    # free these three before reading any of the moved children
    del parent, left, right
    for child_id in moved_children:
        child = read_node(index_file, child_id)
        child.parent_id = right_id
        write_node(index_file, child)
        del child


def insert_index(filename, key, value):
    validate_unsigned(key)
    validate_unsigned(value)
    with open(filename, "r+b") as index_file:
        root_id = check_index(index_file)
        if root_id == 0:
            node = Node(1)
            node.num_keys = 1
            node.keys[0] = key
            node.values[0] = value
            write_node(index_file, node)
            index_file.seek(8)
            index_file.write(node.block_id.to_bytes(8, "big"))
            return

        # find duplicates before splitting so a rejected insert leaves the file alone
        if find_pair(index_file, root_id, key) is not None:
            raise ValueError(f"Key {key} already exists")
        node = read_tree_node(index_file, root_id, 0)
        root_full = node.num_keys == MAX_KEYS
        del node
        if root_full:
            _, new_root_id = read_header(index_file)
            node = Node(new_root_id)
            node.children[0] = root_id
            write_node(index_file, node)
            del node
            split_child(index_file, new_root_id, 0)
            root_id = new_root_id
            index_file.seek(8)
            index_file.write(root_id.to_bytes(8, "big"))

        block_id = root_id
        parent_id = 0
        while True:
            node = read_tree_node(index_file, block_id, parent_id)
            position = 0
            while position < node.num_keys and node.keys[position] < key:
                position += 1
            if node.children[0] == 0:
                for slot in range(node.num_keys, position, -1):
                    node.keys[slot] = node.keys[slot - 1]
                    node.values[slot] = node.values[slot - 1]
                node.keys[position] = key
                node.values[position] = value
                node.num_keys += 1
                write_node(index_file, node)
                return

            child_id = node.children[position]
            del node
            child = read_tree_node(index_file, child_id, block_id)
            child_full = child.num_keys == MAX_KEYS
            del child
            if child_full: #gotta split now
                split_child(index_file, block_id, position)
                node = read_tree_node(index_file, block_id, parent_id)
                if key > node.keys[position]:
                    position += 1
                child_id = node.children[position]
                del node
            parent_id = block_id
            block_id = child_id


def search_index(filename, key):
    validate_unsigned(key)
    with open(filename, "rb") as index_file:
        root_id = check_index(index_file)
        pair = find_pair(index_file, root_id, key)
        if pair is not None:
            return pair
    raise ValueError(f"Key {key} not found")


def traverse_tree(index_file, block_id, parent_id, output_file=None):
    node = read_tree_node(index_file, block_id, parent_id)
    key_count = node.num_keys
    del node

    for position in range(key_count+1):
        node = read_tree_node(index_file, block_id, parent_id)
        child_id = node.children[position]
        if position < key_count:
            key = node.keys[position]
            value = node.values[position]
        # dont keep the parent node in memory while visiting its child
        del node
        if child_id != 0:
            traverse_tree(index_file, child_id, block_id, output_file)
        if position < key_count:
            print(f"{key},{value}", file=output_file)


def print_index(filename):
    with open(filename, "rb") as index_file:
        root_id = check_index(index_file)
        if root_id != 0:
            traverse_tree(index_file, root_id, 0)

def load_index(filename, csv_filename):
    with open(filename, "rb") as index_file:
        root_id = check_index(index_file)
        if root_id != 0:
            node = read_tree_node(index_file, root_id, 0)
            del node

    count = 0
    with open(csv_filename, "r", encoding="utf-8", newline="") as input_file:
        reader = csv.reader(input_file, strict=True)
        try:
            for row in reader:
                if len(row) != 2:
                    raise ValueError("Expected a key and value separated by a comma")
                key = int(row[0])
                value = int(row[1])
                insert_index(filename, key, value)
                count += 1
        except (ValueError, csv.Error, OSError) as error:
            raise ValueError(f"CSV line {max(1, reader.line_num)}: {error}") from error
    return count


def extract_index(filename, csv_filename):
    with open(filename, "rb") as index_file:
        root_id = check_index(index_file)
        if root_id != 0:
            node = read_tree_node(index_file, root_id, 0)
            del node

        with open(csv_filename, "x", encoding="utf-8", newline="") as output_file:
            if root_id != 0:
                traverse_tree(index_file, root_id, 0, output_file)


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
    print_parser = commands.add_parser("print", help="Print all key/value pairs in order")
    print_parser.add_argument("filename", help="Name of the index file")
    load_parser = commands.add_parser("load", help="Load key/value pairs from a CSV file")
    load_parser.add_argument("filename", help="Name of the index file")
    load_parser.add_argument("csv_filename", help="Name of the input CSV file")
    extract_parser = commands.add_parser("extract", help="Save all key/value pairs to a new CSV file")
    extract_parser.add_argument("filename", help="Name of the index file")
    extract_parser.add_argument("csv_filename", help="Name of the new output CSV file")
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
        elif args.command == "print":
            print_index(args.filename)
        elif args.command == "load":
            count = load_index(args.filename, args.csv_filename)
            print(f"Loaded {count} key/value pairs")
        elif args.command == "extract":
            extract_index(args.filename, args.csv_filename)
            print(f"Extracted key/value pairs to: {args.csv_filename}")
    except (OSError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
