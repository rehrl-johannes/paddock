# Pinned release: libcurl4t64 below only exists from 24.04 on.
FROM ubuntu:24.04

# Set by BuildKit for each platform being built (amd64, arm64 or arm).
ARG TARGETARCH
# REPO_NAME, RUNNER_NAME and REG_TOKEN are passed at runtime by Paddock.
# No secrets are baked into the image.

RUN apt-get update -y && apt-get upgrade -y && apt-get install -y  \
    curl  \
    ca-certificates  \
    gnupg2  \
    tar  \
    jq \
    libicu-dev \
    libssl-dev \
    libkrb5-3 \
    zlib1g \
    libcurl4t64 \
    libunwind8 \
    libuuid1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /actions-runner

RUN case "$TARGETARCH" in \
        amd64) RUNNER_ARCH=x64;   RUNNER_SHA=048024cd2c848eb6f14d5646d56c13a4def2ae7ee3ad12122bee960c56f3d271 ;; \
        arm64) RUNNER_ARCH=arm64; RUNNER_SHA=f44255bd3e80160eb25f71bc83d06ea025f6908748807a584687b3184759f7e4 ;; \
        arm)   RUNNER_ARCH=arm;   RUNNER_SHA=84a25196caf971d0c634e32864731e773e1668235f799666fc0ec40ac666a0ab ;; \
        *) echo "Unsupported TARGETARCH: '$TARGETARCH'" >&2; exit 1 ;; \
    esac && \
    curl -o actions-runner.tar.gz -fL "https://github.com/actions/runner/releases/download/v2.334.0/actions-runner-linux-${RUNNER_ARCH}-2.334.0.tar.gz" && \
    echo "${RUNNER_SHA}  actions-runner.tar.gz" | sha256sum -c

RUN tar xzf ./actions-runner.tar.gz

RUN useradd -m runner
COPY register-runner.sh /home/runner/register-runner.sh
RUN chmod +x /home/runner/register-runner.sh

USER runner
WORKDIR /home/runner

CMD [ "./register-runner.sh" ]