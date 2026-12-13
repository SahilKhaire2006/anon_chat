pipeline {
    agent any

    triggers {
        // Jenkins SCM Polling: checks Git repository every 5 minutes
        pollSCM('H/5 * * * *')
    }

    environment {
        APP_NAME       = 'anon-group-chat'
        IMAGE_TAG      = "${env.BUILD_NUMBER}"
        DOCKER_IMAGE   = "${env.DOCKER_REPO ?: 'anon-group-chat'}:${env.BUILD_NUMBER}"
        // Set these in Jenkins Credentials / Global Environment Variables:
        // AWS_REGION, S3_BUCKET, CLOUDFRONT_DISTRIBUTION_ID, EC2_HOST, EC2_USER, WS_PUBLIC_URL
        AWS_REGION     = "${env.AWS_REGION ?: 'ap-south-1'}"
        S3_BUCKET      = "${env.S3_BUCKET ?: 'your-s3-frontend-bucket'}"
        CF_DIST_ID     = "${env.CLOUDFRONT_DISTRIBUTION_ID ?: ''}"
        WS_PUBLIC_URL  = "${env.WS_PUBLIC_URL ?: ''}"
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm
            }
        }

        stage('Test Backend') {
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

        stage('Build Docker Image') {
            steps {
                dir('backend') {
                    sh "docker build -t ${DOCKER_IMAGE} -t ${APP_NAME}:latest ."
                }
            }
        }

        stage('Deploy Frontend to S3 & CDN') {
            when {
                expression { return env.S3_BUCKET != 'your-s3-frontend-bucket' }
            }
            steps {
                script {
                    if (env.WS_PUBLIC_URL?.trim()) {
                        writeFile file: 'frontend/config.js', text: """window.CHAT_CONFIG = {\n  wsUrl: "${env.WS_PUBLIC_URL}"\n};\n"""
                    }
                }
                sh '''
                    aws s3 sync frontend/ s3://${S3_BUCKET}/ --delete --region ${AWS_REGION}
                '''
                script {
                    if (env.CF_DIST_ID?.trim()) {
                        sh "aws cloudfront create-invalidation --distribution-id ${CF_DIST_ID} --paths '/*'"
                    }
                }
            }
        }

        stage('Deploy Backend to EC2') {
            when {
                expression { return env.EC2_HOST?.trim() }
            }
            steps {
                withCredentials([sshUserPrivateKey(credentialsId: 'ec2-ssh-key', keyFileVariable: 'SSH_KEY')]) {
                    sh '''
                        docker save ${APP_NAME}:latest | gzip > ${APP_NAME}.tar.gz
                        scp -i "${SSH_KEY}" -o StrictHostKeyChecking=no ${APP_NAME}.tar.gz ${EC2_USER:-ubuntu}@${EC2_HOST}:/tmp/${APP_NAME}.tar.gz
                        ssh -i "${SSH_KEY}" -o StrictHostKeyChecking=no ${EC2_USER:-ubuntu}@${EC2_HOST} "
                            docker load < /tmp/${APP_NAME}.tar.gz &&
                            rm -f /tmp/${APP_NAME}.tar.gz &&
                            docker rm -f ${APP_NAME} || true &&
                            docker run -d --name ${APP_NAME} --restart unless-stopped -p 8000:8000 -e CORS_ORIGINS='*' ${APP_NAME}:latest
                        "
                        rm -f ${APP_NAME}.tar.gz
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
