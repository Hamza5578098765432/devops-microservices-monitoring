
pipeline {
    agent any

    parameters {
        booleanParam(
            name: 'DEPLOY_K8S',
            defaultValue: false,
            description: 'Deploy to Kubernetes'
        )
        booleanParam(
            name: 'CLEANUP_K8S',
            defaultValue: false,
            description: 'Delete the Kubernetes deployment and namespace'
        )
    }

    environment {
        PATH = "/usr/local/bin:${env.PATH}"
        IMAGE_TAG = "${BUILD_NUMBER}"
        DOCKERHUB_USER = "hamzaiqbal50"
        DOCKER_REPO = "hamzaiqbal50/devops-microservices"
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm
                sh 'git status --short'
            }
        }

        stage('Build and Unit Test') {
            steps {
                sh '''
                    python3 -m venv .venv
                    .venv/bin/python -m pip install --upgrade pip
                    .venv/bin/python -m pip install -r requirements-dev.txt
                    .venv/bin/python -m pytest -q tests/unit
                '''
            }
        }

        stage('Functional Test') {
            steps {
                sh 'docker --version'
                sh 'docker compose up --build -d'

                sh '''
                    for i in $(seq 1 60); do
                        if curl -fsS http://localhost:8003/health; then
                            break
                        fi
                        if [ "$i" -eq 60 ]; then
                            echo "Orders service did not become healthy"
                            docker compose logs
                            exit 1
                        fi
                        sleep 2
                    done
                '''

                sh '''
                    RUN_SELENIUM=1 RUN_INTEGRATION=1 \
                    .venv/bin/python -m pytest -q tests/functional
                '''
            }

            post {
                always {
                    sh 'docker compose down -v || true'
                }
            }
        }

        stage('Docker Image Creation') {
            steps {
                sh '''
                    docker build -t "$DOCKER_REPO:catalog-$IMAGE_TAG" \
                        -f services/catalog/Dockerfile .

                    docker build -t "$DOCKER_REPO:inventory-$IMAGE_TAG" \
                        -f services/inventory/Dockerfile .

                    docker build -t "$DOCKER_REPO:orders-$IMAGE_TAG" \
                        -f services/orders/Dockerfile .
                '''
            }
        }

        stage('DockerHub Push') {
            steps {
                withCredentials([
                    usernamePassword(
                        credentialsId: 'dockerhub-creds',
                        usernameVariable: 'DH_USER',
                        passwordVariable: 'DH_PASS'
                    )
                ]) {
                    sh '''
                        echo "$DH_PASS" | docker login \
                            -u "$DH_USER" --password-stdin

                        docker push "$DOCKER_REPO:catalog-$IMAGE_TAG"
                        docker push "$DOCKER_REPO:inventory-$IMAGE_TAG"
                        docker push "$DOCKER_REPO:orders-$IMAGE_TAG"
                    '''
                }
            }
        }

        stage('Kubernetes Deployment') {
            when {
                expression { params.DEPLOY_K8S == true }
            }
            steps {
                sh '''
                    kubectl apply -f k8s/database.yaml

                    sed \
                      -e "s|:catalog-latest|:catalog-$IMAGE_TAG|g" \
                      -e "s|:inventory-latest|:inventory-$IMAGE_TAG|g" \
                      -e "s|:orders-latest|:orders-$IMAGE_TAG|g" \
                      k8s/apps.yaml | kubectl apply -f -

                    kubectl apply -f k8s/monitoring.yaml

                    kubectl rollout status deployment/catalog \
                        -n devops-demo --timeout=180s

                    kubectl rollout status deployment/inventory \
                        -n devops-demo --timeout=180s

                    kubectl rollout status deployment/orders \
                        -n devops-demo --timeout=180s
                '''
            }
        }

        stage('Kubernetes Cleanup') {
            when {
                expression { params.CLEANUP_K8S == true }
            }
            steps {
                sh '''
                    kubectl delete namespace devops-demo \
                        --ignore-not-found=true
                '''
            }
        }
    }

    post {
        always {
            sh 'docker logout || true'
        }

        success {
            echo 'DevOps pipeline completed successfully.'
        }

        failure {
            echo 'Pipeline failed. Check the stage logs.'
        }
    }
}
