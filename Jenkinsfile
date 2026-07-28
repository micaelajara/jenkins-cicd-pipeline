pipeline {
    agent any
    options {
        timestamps()
        buildDiscarder(logRotator(numToKeepStr: '20'))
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
                    python3 -m venv venv
                    . venv/bin/activate
                    pip install --upgrade pip
                    pip install -r requirements.txt
                '''
            }
        }

        stage('Lint') {
            steps {
                sh '''
                    . venv/bin/activate
                    ruff check app tests
                '''
            }
        }

        stage('Test') {
            steps {
                sh '''
                    . venv/bin/activate
                    pytest --junitxml=results.xml -v
                '''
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
