# CI/CD Deploy Setup

Before the pipeline can SSH into your server, add these four secrets to your
GitHub repository:  
**Settings → Secrets and variables → Actions → New repository secret**

| Secret name      | Value                                              |
|------------------|----------------------------------------------------|
| `SERVER_HOST`    | Your server's IP address (e.g. `82.115.19.219`)   |
| `SERVER_USER`    | SSH username (e.g. `root` or `ubuntu`)             |
| `SERVER_SSH_KEY` | Contents of your **private** SSH key (`~/.ssh/id_rsa`) |
| `PROJECT_PATH`   | Absolute path to the project on the server (e.g. `/home/ubuntu/MotamedeShahr`) |
| `SERVER_PORT`    | *(optional)* SSH port — defaults to `22`          |

## Generating an SSH key pair for CI (recommended)

Run this on your **local machine** to create a dedicated key:

```bash
ssh-keygen -t ed25519 -C "github-actions" -f ~/.ssh/github_actions_deploy
```

Then add the **public key** to `~/.ssh/authorized_keys` on the server:

```bash
cat ~/.ssh/github_actions_deploy.pub | ssh user@your-server "cat >> ~/.ssh/authorized_keys"
```

Copy the **private key** into the `SERVER_SSH_KEY` secret:

```bash
cat ~/.ssh/github_actions_deploy
```

## Pipeline flow

```
push / PR to main
       │
       ▼
  ┌─────────┐
  │  lint   │  flake8 + black --check
  └────┬────┘
       │ pass
       ▼
  ┌─────────┐
  │  test   │  pytest (with Postgres service container)
  └────┬────┘
       │ pass  (push to main only)
       ▼
  ┌─────────┐
  │ deploy  │  SSH → cd PROJECT_PATH && bash update.sh
  └─────────┘
```

PRs only run lint + test — deploy never runs on a PR.
