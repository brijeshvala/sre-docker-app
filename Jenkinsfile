pipeline {
    agent any

    environment {
        APP_NAME = "web-app"
        DOCKER_IMAGE = "local-web-app:${BUILD_NUMBER}"
    }

    stages {
        stage('Lint & Validate') {
            steps {
                echo 'Validating Docker Compose setup...'
                sh 'docker compose config'
            }
        }

        stage('Build Image') {
            steps {
                echo "Building Docker image: ${DOCKER_IMAGE}"
                sh "docker build -t ${DOCKER_IMAGE} ./app"
            }
        }

        stage('Zero-Downtime Deployment') {
            steps {
                echo 'Deploying updated application container...'
                sh '''
                    docker build -t local-web-app:latest ./app
                    docker compose up -d --no-deps --build web-app
                '''
            }
        }

        stage('Post-Deployment Healthcheck') {
            steps {
                script {
                    sleep 5
                    sh 'curl -f http://web-app:80 || exit 1'
                }
            }
        }
    }

    post {
        success {
            echo 'Deployment completed successfully!'
        }
        failure {
            echo 'Deployment failed. Rolling back container...'
            sh 'docker compose restart web-app'
        }
    }
}
