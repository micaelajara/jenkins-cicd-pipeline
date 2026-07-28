# jenkins-cicd-pipeline

A declarative Jenkins pipeline (Checkout → Setup → Lint → Test → Build → Deploy) for a small checkout-flow validation library — email format, card-number Luhn checksum, and order-total math that rejects invalid quantity/price at the boundary.

**Run for real:** built and executed against a local Jenkins instance (2.568.1, workflow-aggregator + git + junit plugins) before this was written up — this isn't an untested Jenkinsfile sitting in a repo. Build #3: **SUCCESS in 34s**, 25/25 tests passed, artifact and JUnit results archived.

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
| Setup | Creates a venv, installs `requirements.txt` |
| Lint | `ruff check app tests` |
| Test | `pytest --junitxml=results.xml -v` — 25 tests |
| Build | Packages `app/` into `app-build.tar.gz` — no compile step needed for pure Python, but a real "produce the deployable artifact" step |
| Deploy (simulated) | Copies the artifact to `deploy/`, with an explicit `echo` that this is a stand-in — a real pipeline would push to a registry or staging server here, typically gated by branch or a manual approval |
| `post { always }` | Publishes JUnit results (`junit` step) and archives the artifact + results.xml (`archiveArtifacts`), so they show up on the build page even if an earlier stage fails |

## Jenkins vs. GitHub Actions (what actually differs)

I already had CI/CD in [`saucedemo-playwright-ci`](https://github.com/micaelajara/saucedemo-playwright-ci) and [`restful-booker-api-tests`](https://github.com/micaelajara/restful-booker-api-tests) — both GitHub Actions. The concepts transfer almost 1:1 (stages ≈ jobs/steps, `post` ≈ `if: always()`, `archiveArtifacts` ≈ `upload-artifact`), but two things are genuinely different, and are the reason a lot of larger/older companies still run Jenkins:

- **Jenkins is self-hosted.** There's no managed runner — *you* stand up the server, manage its plugins, and provision the agents that execute builds. GitHub Actions' entire selling point is that GitHub runs all of that for you.
- **The plugin ecosystem is the actual product.** Pipeline support, Git integration, JUnit reporting — none of that is built into core Jenkins. It's plugins, and picking/maintaining the right set is part of the job. GitHub Actions ships an opinionated syntax with most of this baked in.

Practical consequence for this repo: because Jenkins isn't managed infrastructure, there's no way to have GitHub auto-run this pipeline the way `.github/workflows/*.yml` does elsewhere in my repos. The build evidence above is real, but it's from a Jenkins instance I stood up for this — not something that reruns on every push to this repo.

## Run it yourself

```
# Jenkins needs a JVM — any recent JDK works
java -jar jenkins.war --httpPort=8080

# Install the Pipeline, Git, and JUnit plugins (Manage Jenkins → Plugins,
# or the jenkins-plugin-manager CLI), then create a Pipeline job pointing
# at this repo with Script Path: Jenkinsfile
```

## Stack

Jenkins (declarative pipeline), Python, pytest, ruff.
