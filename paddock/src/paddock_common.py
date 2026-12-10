"""Shared helpers for the Paddock manager and watcher."""
import contextlib
import fcntl
import os
import platform

import requests

API = 'https://api.github.com'

# Every container Paddock creates carries this label; it is the only way
# Paddock identifies its own containers, so nothing else on the host is touched.
REPO_LABEL = 'repo_full_name'

# Serialises container changes between the manager and the watcher, so the
# watcher never recreates a container the manager is deliberately removing.
LOCK_FILE = '/run/paddock.lock'

REQUEST_TIMEOUT = 30


def get_architecture():
    arch = platform.machine()
    if arch == 'aarch64':
        return 'arm64'
    elif arch == 'x86_64':
        return 'x64'
    elif arch == 'armv7l':
        return 'arm'
    elif arch.startswith('arm'):
        raise RuntimeError(f'Unsupported ARM version: {arch} (minimum ARMv7 required)')
    else:
        raise RuntimeError(f'Unsupported architecture: {arch}')


def get_image():
    """Image to run. PADDOCK_IMAGE in /etc/paddock/env.list can pin a digest,
    e.g. docker.io/johannesrehrl/github-runners@sha256:..."""
    return os.environ.get('PADDOCK_IMAGE') or f'docker.io/johannesrehrl/github-runners:{get_architecture()}'


def require_env(name):
    value = os.environ.get(name)
    if not value:
        raise RuntimeError(f'{name} is not set')
    return value


def github_session(pat):
    session = requests.Session()
    session.headers.update({
        'Authorization': f'Bearer {pat}',
        'Accept': 'application/vnd.github+json',
        'X-GitHub-Api-Version': '2022-11-28',
    })
    return session


def container_name(repo_full_name):
    # Built from owner and repo, so user/foo and org/foo do not collide.
    return repo_full_name.replace('/', '-') + '-runner'


@contextlib.contextmanager
def paddock_lock():
    # A fresh open file description per acquisition, so flock also excludes
    # other threads of the same process, not only other processes.
    with open(LOCK_FILE, 'w') as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(f, fcntl.LOCK_UN)


def get_registration_token(session, repo_full_name):
    res = session.post(f'{API}/repos/{repo_full_name}/actions/runners/registration-token',
                       timeout=REQUEST_TIMEOUT)
    res.raise_for_status()
    return res.json()['token']


def run_runner(docker_client, image, repo_full_name, token):
    """Start a runner container. It only gets a short-lived, single-repo
    registration token: the PAT never enters the container, so workflow jobs
    cannot read it."""
    name = container_name(repo_full_name)
    return docker_client.containers.run(
        image=image,
        environment={
            'REPO_NAME': repo_full_name,
            'REG_TOKEN': token,
            'RUNNER_NAME': name,
        },
        labels={REPO_LABEL: repo_full_name},
        name=name,
        detach=True,
    )
