# The toolbox: everything needed to build and run the OS.
# (busybox gives the tests a tiny web server to fetch pages from.)
FROM debian:bookworm-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
       make \
       gcc-i686-linux-gnu \
       binutils-i686-linux-gnu \
       qemu-system-x86 \
       busybox \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /os
CMD ["make", "run"]
