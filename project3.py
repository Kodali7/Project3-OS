import argparse
import sys


BLOCK_SIZE = 512
MAGIC_NUMBER = b"4348PRJ3"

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


def main():
    parser = argparse.ArgumentParser(description="Manage a B-tree index file.")
    commands = parser.add_subparsers(dest="command", required=True)
    create_parser = commands.add_parser("create", help="Create an empty index file")
    create_parser.add_argument("filename", help="Name of the new index file")
    args = parser.parse_args()

    try:
        if args.command == "create":
            create_index(args.filename)
    except (OSError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

    print(f"Created index file: {args.filename}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
