# Practice-OS-1

A tiny practice operating system. It starts a (pretend) computer and prints a message on the screen.

## Quick start

You only need [Docker](https://www.docker.com/).

```bash
docker build -t practice-os .
```

```bash
docker run --rm -it -v "$PWD":/os practice-os make run
```

To quit, press **Ctrl+A** then **X**.

For every step of how it was made, and why, see [steps.md](steps.md).
