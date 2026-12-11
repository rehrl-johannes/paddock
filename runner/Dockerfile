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

# GitHub stopped publishing 32-bit ARM runners after 2.338.2 (deprecated in
# 2.333.0), so armv7 stays on that last release.
RUN case "$TARGETARCH" in \
        amd64) RUNNER_ARCH=x64;   RUNNER_VERSION=2.339.0; RUNNER_SHA=f0838d46be1acab720e7d01fdb60ff7b3b5b6c763c3de9d045aadfcbbb4a1599 ;; \
        arm64) RUNNER_ARCH=arm64; RUNNER_VERSION=2.339.0; RUNNER_SHA=e129f0ffb318df105d5bfe077981e1e064fda500be5e9f115574f490d0e21429 ;; \
        arm)   RUNNER_ARCH=arm;   RUNNER_VERSION=2.338.2; RUNNER_SHA=9677d6171f2c60040efc9111c4e7dd34fdd714cd7b24b171a7925eba7d09c5fa ;; \
        *) echo "Unsupported TARGETARCH: '$TARGETARCH'" >&2; exit 1 ;; \
    esac && \
    curl -o actions-runner.tar.gz -fL "https://github.com/actions/runner/releases/download/v${RUNNER_VERSION}/actions-runner-linux-${RUNNER_ARCH}-${RUNNER_VERSION}.tar.gz" && \
    echo "${RUNNER_SHA}  actions-runner.tar.gz" | sha256sum -c

RUN tar xzf ./actions-runner.tar.gz

RUN useradd -m runner
COPY register-runner.sh /home/runner/register-runner.sh
RUN chmod +x /home/runner/register-runner.sh

USER runner
WORKDIR /home/runner

CMD [ "./register-runner.sh" ]