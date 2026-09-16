pipeline {
    // Runs every stage inside a throwaway python:3.11-slim container instead
    // of on the Jenkins host: the exact Python version is pinned by the
    // image tag, not by whatever happens to be installed on the agent, and
    // nothing (pip packages, ruff config) leaks between builds or pollutes
    // the host. A venv is no longer needed for isolation — the container
    // already is one — so Setup installs straight into it.
    agent {
        docker { image 'python:3.11-slim' }
    }
    options {
        buildDiscarder(logRotator(numToKeepStr: '20'))
    }
    environment {
        // The container runs as the host's UID with no passwd entry, so it
        // has no $HOME by default and pip's user-install fallback (~/.local)
        // fails with a permission error. Point it at the workspace, which is
        // the one directory this container is guaranteed to be able to write.
        HOME = "${env.WORKSPACE}"
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm
            }
        }

        stage('Setup') {
            steps {
                sh '''
                    pip install --upgrade pip
                    pip install -r requirements.txt
                '''
            }
        }

        stage('Lint') {
            steps {
                // Invoked via `python3 -m` instead of the bare `ruff`/`pytest`
                // binaries: pip's --user install puts console scripts in
                // $HOME/.local/bin, which isn't on PATH inside this image,
                // and this sidesteps that entirely.
                sh 'python3 -m ruff check app tests'
            }
        }

        stage('Test') {
            steps {
                sh 'python3 -m pytest --junitxml=results.xml -v'
            }
        }

        stage('Build') {
            steps {
                // Packaging the app as a deployable artifact. No compiled
                // step needed for a pure-Python app — the "build" is
                // producing the thing that would actually get shipped.
                sh 'tar czf app-build.tar.gz app/ requirements.txt'
            }
        }

        stage('Deploy (simulated)') {
            steps {
                sh 'mkdir -p deploy && cp app-build.tar.gz deploy/'
                echo 'Simulated deploy: artifact copied to deploy/. A real pipeline would push this to a registry or staging server here, usually gated by branch (main only) or a manual approval step.'
            }
        }
    }

    post {
        always {
            junit 'results.xml'
            archiveArtifacts artifacts: 'app-build.tar.gz, results.xml', fingerprint: true
        }
    }
}
