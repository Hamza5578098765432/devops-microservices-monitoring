pipeline {
  agent any

  parameters {
    booleanParam(name: 'DEPLOY_K8S', defaultValue: false, description: 'Deploy to Kubernetes')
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
      }
    }

    stage('Build and Unit Tests') {
      steps {
        sh 'python3 -m pip install -r requirements-dev.txt'
        sh 'python3 -m pytest -q tests/unit'
      }
    }

    stage('Functional Tests') {
      steps {
        sh 'docker compose up --build -d'
        sh 'for i in $(seq 1 60); do if curl -fsS http://localhost:8003/health; then exit 0; fi; sleep 2; done; exit 1'
        sh 'RUN_SELENIUM=1 RUN_INTEGRATION=1 python3 -m pytest -q tests/functional'
      }
      post {
        always {
          sh 'docker compose down -v || true'
        }
      }
    }

    stage('Build Docker Images') {
      steps {
        sh 'docker build -t "$DOCKER_REPO:catalog-$IMAGE_TAG" -f services/catalog/Dockerfile .'
        sh 'docker build -t "$DOCKER_REPO:inventory-$IMAGE_TAG" -f services/inventory/Dockerfile .'
        sh 'docker build -t "$DOCKER_REPO:orders-$IMAGE_TAG" -f services/orders/Dockerfile .'
      }
    }

    stage('Push to Docker Hub') {
      steps {
        withCredentials([usernamePassword(credentialsId: 'dockerhub-creds', usernameVariable: 'DH_USER', passwordVariable: 'DH_PASS')]) {
          sh 'echo "$DH_PASS" | docker login -u "$DH_USER" --password-stdin'
          sh 'docker push "$DOCKER_REPO:catalog-$IMAGE_TAG"'
          sh 'docker push "$DOCKER_REPO:inventory-$IMAGE_TAG"'
          sh 'docker push "$DOCKER_REPO:orders-$IMAGE_TAG"'
        }
      }
    }

    stage('Kubernetes Deployment') {
      when {
        expression { params.DEPLOY_K8S == true }
      }
      steps {
        sh 'kubectl apply -f k8s/database.yaml'
        sh 'sed -e "s|:catalog-latest|:catalog-$IMAGE_TAG|g" -e "s|:inventory-latest|:inventory-$IMAGE_TAG|g" -e "s|:orders-latest|:orders-$IMAGE_TAG|g" k8s/apps.yaml | kubectl apply -f -'
        sh 'kubectl apply -f k8s/monitoring.yaml'
        sh 'kubectl rollout status deployment/catalog -n devops-demo --timeout=180s'
        sh 'kubectl rollout status deployment/inventory -n devops-demo --timeout=180s'
        sh 'kubectl rollout status deployment/orders -n devops-demo --timeout=180s'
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
