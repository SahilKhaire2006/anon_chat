pipeline {
    agent any

    triggers {
        // Triggered immediately by GitHub Webhook (http://<EC2_IP>:8080/github-webhook/)
        githubPush()
    }

    environment {
        APP_NAME      = 'anon-group-chat'
        AWS_REGION    = "${env.AWS_REGION ?: 'ap-south-1'}"
        S3_BUCKET     = "${env.S3_BUCKET ?: 'anon-group-chat-web-50ff8a8e'}"
        WS_PUBLIC_URL = "${env.WS_PUBLIC_URL ?: 'ws://43.205.229.169:8000/ws'}"
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm
            }
        }

        stage('Test Backend') {
            when {
                anyOf {
                    changeset "backend/**"
                    changeset "Jenkinsfile"
                    expression { return currentBuild.number == 1 }
                }
            }
            steps {
                dir('backend') {
                    sh '''
                        python3 -m venv .venv
                        . .venv/bin/activate
                        pip install --no-cache-dir -r requirements.txt
                        pytest -v
                    '''
                }
            }
        }

        stage('Deploy Backend on EC2') {
            when {
                anyOf {
                    changeset "backend/**"
                    changeset "Jenkinsfile"
                    expression { return currentBuild.number == 1 }
                }
            }
            steps {
                dir('backend') {
                    sh '''
                        docker build -t ${APP_NAME}:${BUILD_NUMBER} -t ${APP_NAME}:latest .
                        docker rm -f ${APP_NAME} || true
                        docker run -d \
                          --name ${APP_NAME} \
                          --restart unless-stopped \
                          -p 8000:8000 \
                          -e CORS_ORIGINS="*" \
                          ${APP_NAME}:latest
                    '''
                }
            }
        }

        stage('Deploy Frontend to S3') {
            when {
                anyOf {
                    changeset "frontend/**"
                    changeset "Jenkinsfile"
                    expression { return currentBuild.number == 1 }
                }
            }
            steps {
                script {
                    if (env.WS_PUBLIC_URL?.trim()) {
                        writeFile file: 'frontend/config.js', text: """window.CHAT_CONFIG = {\n  wsUrl: "${env.WS_PUBLIC_URL}"\n};\n"""
                    }
                }
                withCredentials([
                    string(credentialsId: 'aws-access-key-id', variable: 'AWS_ACCESS_KEY_ID'),
                    string(credentialsId: 'aws-secret-access-key', variable: 'AWS_SECRET_ACCESS_KEY')
                ]) {
                    sh '''
                        aws s3 sync frontend/ s3://${S3_BUCKET}/ --delete --region ${AWS_REGION}
                    '''
                }
            }
        }
    }

    post {
        always {
            cleanWs()
        }
    }
}
