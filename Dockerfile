# A toolbox with everything build.sh needs, so you don't have to install anything.
FROM ubuntu:24.04
RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates curl squashfs-tools xorriso \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /fenestra
CMD ["./build.sh"]
