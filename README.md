# jenkins-cicd-pipeline

A declarative Jenkins pipeline (Checkout → Setup → Lint → Test → Build → Deploy) for a small checkout-flow validation library — email format, card-number Luhn checksum, and order-total math that rejects invalid quantity/price at the boundary.

**Run for real:** built and executed against a local Jenkins instance (2.568.3, workflow-aggregator + git + junit + docker-workflow plugins) before this was written up — this isn't an untested Jenkinsfile sitting in a repo. Latest run, build #5: **SUCCESS**, 25/25 tests passed inside a `python:3.11-slim` container, artifact and JUnit results archived.

## Why this app, not a toy example

`app/validators.py` isn't `add(a, b)`. `calculate_order_total()` rejects negative and zero quantity, and negative price, at the input boundary — the exact bug class found live in [`juice-shop-checkout-security`](https://github.com/micaelajara/juice-shop-checkout-security): an API that accepted `quantity: -5` with no validation and honored the resulting negative total all the way through checkout. Same day, same root cause, two different tools: there I found the bug by testing an app that doesn't validate; here I wrote the validation that would have prevented it.

## The pipeline (`Jenkinsfile`)

```
Checkout → Setup → Lint → Test → Build → Deploy (simulated)
                                              ↓
                              post { always: junit + archiveArtifacts }
```

| Stage | What it does |
|---|---|
| Checkout | `checkout scm` — pulls the Jenkinsfile's own repo |
| Setup | `pip install -r requirements.txt`, straight into the container (no venv needed, see below) |
| Lint | `python3 -m ruff check app tests` |
| Test | `python3 -m pytest --junitxml=results.xml -v` — 25 tests |
| Build | Packages `app/` into `app-build.tar.gz` — no compile step needed for pure Python, but a real "produce the deployable artifact" step |
| Deploy (simulated) | Copies the artifact to `deploy/`, with an explicit `echo` that this is a stand-in — a real pipeline would push to a registry or staging server here, typically gated by branch or a manual approval |
| `post { always }` | Publishes JUnit results (`junit` step) and archives the artifact + results.xml (`archiveArtifacts`), so they show up on the build page even if an earlier stage fails |

## Containerized agent: `agent { docker {...} }`

The pipeline originally ran on `agent any`: whatever Python happened to be installed on the Jenkins host, plus a venv for isolation between builds. That's the setup most teams start with, and it has a real cost: the build depends on the host's state, and "works on the Jenkins server" is its own version of "works on my machine."

Switching to `agent { docker { image 'python:3.11-slim' } }` fixes that: every build runs inside a disposable container pinned to an exact Python version, with nothing installed on the host beyond Docker itself. A venv is no longer needed for isolation (the container already is one), so Setup got simpler, not more complex, as a side effect.

Getting there took three real fixes, not a one-line config change:

1. **Local checkout blocked by default.** Jenkins' git plugin refuses `file://` remotes unless `hudson.plugins.git.GitSCM.ALLOW_LOCAL_CHECKOUT` is explicitly set, to stop a pipeline from reading arbitrary files off the Jenkins server. Expected behavior for a real remote repo; only needed for verifying this locally.
2. **`pip install` failed with `Permission denied: '/.local'`.** The container runs as the host's UID with no matching passwd entry, so it has no `$HOME`, and pip's user-install fallback tried (and failed) to write to `/.local`. Fixed by setting `HOME` to the workspace directory, the one path this container is guaranteed to be able to write to.
3. **`ruff: not found` even after installing it.** Console scripts from a `pip --user` install land in `$HOME/.local/bin`, which isn't on `PATH` inside this image. Rather than wiring `PATH` by hand, both tools are invoked as `python3 -m ruff` / `python3 -m pytest`, which doesn't depend on `PATH` at all.

## Jenkins vs. GitHub Actions (what actually differs)

I already had CI/CD in [`saucedemo-playwright-ci`](https://github.com/micaelajara/saucedemo-playwright-ci) and [`restful-booker-api-tests`](https://github.com/micaelajara/restful-booker-api-tests) — both GitHub Actions. The concepts transfer almost 1:1 (stages ≈ jobs/steps, `post` ≈ `if: always()`, `archiveArtifacts` ≈ `upload-artifact`), but two things are genuinely different, and are the reason a lot of larger/older companies still run Jenkins:

- **Jenkins is self-hosted.** There's no managed runner — *you* stand up the server, manage its plugins, and provision the agents that execute builds. GitHub Actions' entire selling point is that GitHub runs all of that for you.
- **The plugin ecosystem is the actual product.** Pipeline support, Git integration, JUnit reporting — none of that is built into core Jenkins. It's plugins, and picking/maintaining the right set is part of the job. GitHub Actions ships an opinionated syntax with most of this baked in.

Practical consequence for this repo: because Jenkins isn't managed infrastructure, there's no way to have GitHub auto-run this pipeline the way `.github/workflows/*.yml` does elsewhere in my repos. The build evidence above is real, but it's from a Jenkins instance I stood up for this — not something that reruns on every push to this repo.

## Run it yourself

```
# Jenkins needs a JVM — any recent JDK works
java -jar jenkins.war --httpPort=8080

# Install the Pipeline, Git, JUnit, and Docker Pipeline plugins
# (Manage Jenkins → Plugins, or the jenkins-plugin-manager CLI), then
# create a Pipeline job pointing at this repo with Script Path: Jenkinsfile.

# Docker must be installed, and the user running Jenkins needs permission
# to use it (on Linux: in the `docker` group), since the Docker Pipeline
# plugin shells out to `docker run` on the Jenkins host itself.
```

## Stack

Jenkins (declarative pipeline), Docker, Python, pytest, ruff.
