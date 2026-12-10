import traceback

import docker

from paddock_common import (API, REPO_LABEL, REQUEST_TIMEOUT, get_image, get_registration_token,
                            github_session, paddock_lock, require_env, run_runner)


def list_tagged_repos(session, tag):
    """Full names of all repos carrying the topic, across every page of results."""
    repos = set()
    url = f'{API}/user/repos'
    params = {'per_page': 100}
    while url:
        res = session.get(url, params=params, timeout=REQUEST_TIMEOUT)
        res.raise_for_status()
        repos.update(r['full_name'] for r in res.json() if tag in r.get('topics', []))
        url = res.links.get('next', {}).get('url')
        params = None  # the "next" URL already carries the query
    return repos


def remove_container(container):
    container.stop()
    container.remove(force=True)


def start(docker_client, session, image, repo):
    token = get_registration_token(session, repo)
    run_runner(docker_client, image, repo, token)


def main():
    github_pat = require_env('GITHUB_PAT')
    github_tag = require_env('GITHUB_TAG')
    image = get_image()

    print("Scheduled check for changes...")
    docker_client = docker.from_env()
    session = github_session(github_pat)

    # Slow network work happens before taking the lock, so the watcher is not held up.
    new_image_id = docker_client.images.pull(image).id
    wanted = list_tagged_repos(session, github_tag)

    # While the lock is held the watcher cannot recreate the containers removed here.
    with paddock_lock():
        # Only Paddock's own containers: anything else on the host is left alone.
        docker_client.containers.prune(filters={'label': REPO_LABEL})
        containers = docker_client.containers.list(all=True, filters={'label': REPO_LABEL})

        served = set()
        for container in containers:
            repo = container.labels[REPO_LABEL]
            try:
                if repo not in wanted or repo in served:
                    print("Shutting down unneeded runner container:", container.name)
                    remove_container(container)
                elif container.attrs['Image'] != new_image_id:
                    print(f"Restarting {container.name} on new image...")
                    # Token first: if GitHub is unreachable the old runner keeps running.
                    token = get_registration_token(session, repo)
                    remove_container(container)
                    run_runner(docker_client, image, repo, token)
                    served.add(repo)
                else:
                    served.add(repo)
            except Exception:
                print(f"Failed to update runner for {repo}:")
                traceback.print_exc()

        missing = wanted - served
        if not missing:
            print("Check passed, no missing runners.")
        for repo in sorted(missing):
            print("Creating new runner container for", repo)
            try:
                start(docker_client, session, image, repo)
            except Exception:
                print(f"Failed to create runner for {repo}:")
                traceback.print_exc()


if __name__ == '__main__':
    try:
        main()
    except Exception as e:
        print(f"An error occurred: {e}")
        traceback.print_exc()
