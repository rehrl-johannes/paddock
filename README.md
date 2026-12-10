# Paddock

Paddock is a lightweight tool for automating the management of containerised GitHub Actions runners.

## How to install

### Debian

Add the Paddock repository and install:

```bash
curl -1sLf 'https://dl.cloudsmith.io/public/paddock/paddock/setup.deb.sh' | sudo -E bash
sudo apt install paddock
```

During install you will be prompted regarding your Github Personal Access Token and which tag you want to use in order to identify repositories for which runners should be created.

The settings are stored in `/etc/paddock/env.list` (readable by root only). Upgrades keep them. To change them, run:

```bash
sudo dpkg-reconfigure paddock
```

The token stays on the host: runner containers only receive a short-lived registration token for their own repository.

### Pinning the runner image

By default Paddock pulls the latest runner image for your architecture every 15 minutes. To run only an image you have checked, add a digest to `/etc/paddock/env.list`:

```
PADDOCK_IMAGE=docker.io/johannesrehrl/github-runners@sha256:<digest>
```

### Public repositories

Don't tag public repositories: anyone who opens a pull request from a fork can then run code on your runner host.
