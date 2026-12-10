#!/bin/sh

set -eu

# Paddock >= 1.2.0 passes a short-lived registration token. Older Paddock
# versions pass the PAT instead: exchange it here, and never let it reach jobs.
if [ -z "${REG_TOKEN:-}" ] && [ -n "${GITHUB_PAT:-}" ]; then
  REG_TOKEN=$(curl -fsS -X POST -H "Authorization: Bearer ${GITHUB_PAT}" \
    "https://api.github.com/repos/${REPO_NAME}/actions/runners/registration-token" | jq -r .token)
fi
unset GITHUB_PAT

if [ -z "${REG_TOKEN:-}" ] || [ "${REG_TOKEN}" = "null" ]; then
  echo "No runner registration token available" >&2
  exit 1
fi

# Configure the runner
/actions-runner/config.sh \
  --url "https://github.com/${REPO_NAME}" \
  --token "${REG_TOKEN}" \
  --name "${RUNNER_NAME}" \
  --work _work \
  --unattended \
  --replace \
  --ephemeral

# Jobs inherit this environment: drop the token before starting them.
unset REG_TOKEN
exec /actions-runner/run.sh
