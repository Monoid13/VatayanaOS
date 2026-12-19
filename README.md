# Practice-OS-1

A small practice operating system. It starts a (pretend) computer and gives you a command line, with a keyboard, a clock, a memory manager, simple files, command history, several tasks running at once, programs kept behind safety walls, files and folders saved to a disk, the real date and time, and networking: it can ping, look up names and fetch web pages.

## Quick start

You only need [Docker](https://www.docker.com/).

```bash
docker build -t practice-os .
```

```bash
docker run --rm -it -v "$PWD":/os practice-os make run
```

Type `help` to see the commands, and `shutdown` to leave. Files you save go into `disk.img`, so they're still there next time.

To run the automatic checks:

```bash
docker run --rm -v "$PWD":/os practice-os make check
```

For every step of how it was made, and why, see [steps.md](steps.md).
