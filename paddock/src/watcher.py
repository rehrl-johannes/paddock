import threading
import traceback

import docker
from docker.errors import NotFound

from paddock_common import (REPO_LABEL, get_image, get_registration_token, github_session,
                            paddock_lock, require_env, run_runner)

MIN_BACKOFF = 5
MAX_BACKOFF = 300

github_pat = require_env('GITHUB_PAT')
image = get_image()
docker_client = docker.from_env()
session = github_session(github_pat)

# Per-repo delay before recreating, doubled on each consecutive failure so a
# runner that cannot register does not hammer the GitHub API.
backoff = {}
backoff_lock = threading.Lock()


def next_delay(repo, failed):
    with backoff_lock:
        if not failed:
            backoff.pop(repo, None)
            return 0
        delay = min(backoff.get(repo, MIN_BACKOFF / 2) * 2, MAX_BACKOFF)
        backoff[repo] = delay
        return delay


def recreate(dead_id, repo):
    try:
        with paddock_lock():
            try:
                dead = docker_client.containers.get(dead_id)
            except NotFound:
                # The manager removed it on purpose (repo untagged or image update).
                print(f"Container for {repo} was removed by the manager, not recreating.")
                return
            if dead.status == 'running':
                return
            # Token first: if this fails the dead container stays, and the retry finds it.
            token = get_registration_token(session, repo)
            dead.remove(force=True)
            print(f"Creating fresh container for {repo}")
            run_runner(docker_client, image, repo, token)
    except Exception:
        print(f"Could not recreate container for {repo}:")
        traceback.print_exc()
        schedule(dead_id, repo, failed=True)


def schedule(dead_id, repo, failed):
    delay = next_delay(repo, failed)
    if delay == 0:
        recreate(dead_id, repo)
    else:
        print(f"Retrying {repo} in {delay:.0f}s")
        timer = threading.Timer(delay, recreate, args=(dead_id, repo))
        timer.daemon = True
        timer.start()


print("Watching for stopped containers...")
events = docker_client.events(decode=True, filters={
    'type': 'container',
    'event': 'die',
    'label': REPO_LABEL,
})
for event in events:
    attributes = event['Actor']['Attributes']
    repo = attributes.get(REPO_LABEL)
    if not repo:
        continue
    # An ephemeral runner exits 0 after its job; anything else is a failure.
    failed = attributes.get('exitCode', '0') != '0'
    print(f"Container {attributes.get('name')} stopped (exit code {attributes.get('exitCode')}), recreating...")
    schedule(event['Actor']['ID'], repo, failed)

# The stream ends when the Docker daemon restarts: exit non-zero so systemd restarts us.
raise RuntimeError('Docker event stream ended')
