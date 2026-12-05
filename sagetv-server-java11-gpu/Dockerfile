# Build from this directory: docker build -t sagetvopen/sagetv-server-java11-gpu .
# Updating the OS digest or stock release pin requires the affected validation.
FROM ubuntu:26.04@sha256:2260313b31c8c011cd2eebe728008efac1b3982be73eb71348ea2648d2c0e09b AS stock
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates curl python3 \
    && rm -rf /var/lib/apt/lists/*
COPY stock-release.json /stock-release.json
COPY fetch-stock.py /fetch-stock.py
RUN python3 /fetch-stock.py

FROM ubuntu:26.04@sha256:2260313b31c8c011cd2eebe728008efac1b3982be73eb71348ea2648d2c0e09b AS gpu-diagnostics
# Private, separately named distro engine; not SageTV FFmpeg or a seeded plugin.
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg python3 \
    && rm -rf /var/lib/apt/lists/*
COPY gpu-check/bundle_engine.py /bundle_engine.py
RUN python3 /bundle_engine.py

FROM ubuntu:26.04@sha256:2260313b31c8c011cd2eebe728008efac1b3982be73eb71348ea2648d2c0e09b AS production
ARG SOURCE_REVISION=unknown
LABEL org.opencontainers.image.title="SageTV Server Java11 GPU" \
      org.opencontainers.image.source="https://github.com/OpenSageTV/sagetv-dockers" \
      org.opencontainers.image.revision="${SOURCE_REVISION}" \
      org.sagetv.core.flavor="stock" \
      org.sagetv.core.version-policy="blank-keeps-installed-or-explicit-VERSION"
ENV JAVA_HOME=/usr/lib/jvm/java-11-openjdk-amd64 \
    SAGETV_HOME=/opt/sagetv/server PUID=99 PGID=100 JAVA_MEM_MB=1024 \
    OPT_SETPERMS=Y VERSION="" LANG=C.UTF-8 TZ=UTC TINI_SUBREAPER=1
# No application add-ons, system ffmpeg or NVIDIA kernel driver in this image.
# The host supplies GPU devices; NVIDIA's host runtime injects matching libraries.
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
    bash ca-certificates coreutils findutils fontconfig gosu iproute2 net-tools \
    openjdk-11-jre-headless procps python3 tini tzdata util-linux \
    libasound2t64 libavc1394-0 libfaad2 libfreetype6 libgif7 libharfbuzz0b \
    libiec61883-0 libjpeg-turbo8 libnsl2 libpng16-16t64 libraw1394-11 libtiff6 \
    libx11-6 libxext6 libxi6 libxrender1 libxtst6 \
    libva2 libva-drm2 libvpl2 libmfx-gen1.2 intel-media-va-driver-non-free mesa-va-drivers \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --system --create-home --home-dir /opt/sagetv --shell /bin/bash sagetv
COPY --from=stock /stock/server/ /usr/local/share/sagetv-dist/
COPY --from=stock /stock/metadata/ /usr/local/share/sagetv-stock/
COPY --from=gpu-diagnostics /bundle/opt/sagetv-gpu-check/ /opt/sagetv-gpu-check/
COPY gpu-check/ /opt/sagetv-gpu-check/source/
COPY gpu-check/checker.py /usr/local/bin/sagetv-gpu-check
COPY fetch-stock.py /usr/local/lib/sagetv-gpu/fetch-stock.py
COPY rootfs/ /
RUN sed -i 's/\r$//' /usr/local/bin/sagetv-gpu-* \
    && chmod 0755 /usr/local/bin/sagetv-gpu-* \
    && cd /usr/local/share/sagetv-dist \
    && sha256sum -c /usr/local/share/sagetv-stock/protected.sha256 \
    && mkdir -p /opt/sagetv/server /var/media /var/mediaext /var/tv \
    && dpkg-query -W > /usr/local/share/sagetv-stock/os-packages.txt
VOLUME ["/opt/sagetv", "/var/media", "/var/mediaext", "/var/tv"]
EXPOSE 42024/tcp 7818/tcp 8270/udp 31100/udp 31099/tcp 16867/udp 16869/udp 16881/udp 8080/tcp
HEALTHCHECK --interval=15s --timeout=5s --start-period=60s --retries=3 \
    CMD pgrep -f 'java.*sage.Sage' >/dev/null && bash -c 'exec 3<>/dev/tcp/127.0.0.1/42024' || exit 1
ENTRYPOINT ["/usr/bin/tini", "--", "/usr/local/bin/sagetv-gpu-entrypoint"]

FROM production AS debug
RUN apt-get update && apt-get install -y --no-install-recommends \
    binutils file gcc libc6-dev iputils-ping jq lsof strace vainfo \
    && rm -rf /var/lib/apt/lists/*

# A plain docker build must not silently select the larger diagnostic target.
FROM production AS final
