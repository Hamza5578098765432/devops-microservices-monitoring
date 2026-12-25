pipeline {
  agent any
  environment {
    IMAGE_TAG = "${env.BUILD_NUMBER}"
  }
  stages {
    stage('Checkout') { steps { checkout scm } }
    stage('Build and Unit Test') {
      steps {
        sh 'python3 -m pip install -r requirements-dev.txt'
        sh 'pytest -q tests/unit'
      }
    }
    stage('Functional Test') {
      steps {
        sh 'docker compose up --build -d'
        sh 'for i in $(seq 1 60); do if curl -fsS http://localhost:8003/health; then exit 0; fi; sleep 2; done; exit 1'
        sh 'RUN_SELENIUM=1 RUN_INTEGRATION=1 pytest -q tests/functional'
      }
      post { always { sh 'docker compose down -v || true' } }
    }
    stage('Docker Image Creation') {
      steps {
        sh 'docker build -t "devops-demo/catalog:$IMAGE_TAG" -f services/catalog/Dockerfile .'
        sh 'docker build -t "devops-demo/inventory:$IMAGE_TAG" -f services/inventory/Dockerfile .'
        sh 'docker build -t "devops-demo/orders:$IMAGE_TAG" -f services/orders/Dockerfile .'
      }
    }
    stage('DockerHub Push') {
      when { environment name: 'PUBLISH_IMAGES', value: 'true' }
      steps {
        withCredentials([usernamePassword(credentialsId: 'dockerhub-creds', usernameVariable: 'DH_USER', passwordVariable: 'DH_PASS')]) {
          sh 'echo "$DH_PASS" | docker login -u "$DH_USER" --password-stdin'
          sh 'docker tag "devops-demo/catalog:$IMAGE_TAG" "$DOCKERHUB_USER/devops-catalog:$IMAGE_TAG"'
          sh 'docker tag "devops-demo/inventory:$IMAGE_TAG" "$DOCKERHUB_USER/devops-inventory:$IMAGE_TAG"'
          sh 'docker tag "devops-demo/orders:$IMAGE_TAG" "$DOCKERHUB_USER/devops-orders:$IMAGE_TAG"'
          sh 'docker push "$DOCKERHUB_USER/devops-catalog:$IMAGE_TAG"'
          sh 'docker push "$DOCKERHUB_USER/devops-inventory:$IMAGE_TAG"'
          sh 'docker push "$DOCKERHUB_USER/devops-orders:$IMAGE_TAG"'
        }
      }
    }
    stage('Kubernetes Deployment') {
      when { environment name: 'PUBLISH_IMAGES', value: 'true' }
      steps {
        sh 'sed "s|DOCKERHUB_USER|$DOCKERHUB_USER|g; s|:latest|:$IMAGE_TAG|g" k8s/apps.yaml | kubectl apply -f -'
        sh 'kubectl apply -f k8s/database.yaml -f k8s/monitoring.yaml'
        sh 'kubectl rollout status deployment/catalog --timeout=180s'
        sh 'kubectl rollout status deployment/inventory --timeout=180s'
        sh 'kubectl rollout status deployment/orders --timeout=180s'
      }
    }
    stage('Kubernetes Cleanup') {
      when { environment name: 'CLEANUP_K8S', value: 'true' }
      steps { sh 'kubectl delete -f k8s/ --ignore-not-found=true' }
    }
  }
  post {
    always { sh 'docker logout || true' }
    cleanup { echo 'Pipeline cleanup complete; Compose resources were removed after functional tests.' }
  }
}
