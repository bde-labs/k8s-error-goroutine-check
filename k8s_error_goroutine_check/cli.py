import os
import sys

HELP = """Keep the non-nil messages from one goroutine error list.

Usage:
  k8s-error-goroutine-check FILE

The line nil is dropped. Other lines are messages.
Messages print in byte order. No messages left prints nil.

  -h, --help   show this help
"""


def read_file(path):
    descriptor = os.open(path, os.O_RDONLY)
    try:
        chunks = []
        size = 0
        while size < 65537:
            chunk = os.read(descriptor, 65537 - size)
            if not chunk:
                break
            chunks.append(chunk)
            size += len(chunk)
        return b"".join(chunks)
    finally:
        os.close(descriptor)


def fail(message, status):
    sys.stderr.write(message + "\n")
    return status


def main(argv=None, read_bytes=None):
    if argv is None:
        argv = sys.argv[1:]
    if len(argv) == 1 and argv[0] in ("-h", "--help"):
        sys.stdout.write(HELP)
        return 0
    if len(argv) != 1 or argv[0].startswith("-") or "\n" in argv[0] or "\r" in argv[0]:
        return fail("usage", 2)
    if read_bytes is None:
        read_bytes = read_file
    try:
        data = read_bytes(argv[0])
    except OSError:
        return fail("unreadable", 1)
    if len(data) > 65536:
        return fail("too-large", 2)
    try:
        if b"\0" in data:
            raise UnicodeError
        data.decode("utf-8")
    except UnicodeError:
        return fail("bad-encoding", 1)
    lines = data.split(b"\n")
    if not data or data.endswith(b"\n"):
        lines.pop()
    if len(lines) > 256:
        return fail("too-many", 1)
    messages = []
    newline_count = data.count(b"\n")
    for index, line in enumerate(lines):
        if index < newline_count and line.endswith(b"\r"):
            line = line[:-1]
        if line == b"nil":
            continue
        if not 1 <= len(line) <= 64 or any(not (48 <= c <= 57 or 65 <= c <= 90 or 97 <= c <= 122) for c in line):
            return fail("bad-line", 1)
        messages.append(line)
    sys.stdout.write(b"\n".join(sorted(messages)).decode("ascii") + "\n" if messages else "nil\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
