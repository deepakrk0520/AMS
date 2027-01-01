// ShopSphere CI (P1-T10): build and test the microservices and the frontends, build the
// Docker images of the services, publish test results. CI only: nothing is pushed or deployed.
//
// Requires an agent with Maven, Node.js 22+ and the Docker CLI (the project's
// Jenkins image in infrastructure/jenkins has all three). The backend tests
// start PostgreSQL, Redis and RabbitMQ by themselves (Testcontainers). The AMS tests get throwaway containers on
// CI_NETWORK, which are removed at the end.

pipeline {
    agent any

    options {
        timestamps()
        timeout(time: 30, unit: 'MINUTES')
        buildDiscarder(logRotator(numToKeepStr: '20'))
        disableConcurrentBuilds(abortPrevious: true)
    }

    triggers {
        // Used by plain Pipeline jobs; Multibranch jobs are triggered by the GitHub webhook instead.
        githubPush()
    }

    environment {
        BACKEND_DIR  = 'backend'
        FRONTEND_DIR = 'frontend/shopsphere-web'
        SERVICES     = 'config-service discovery-service gateway customer-service catalog-service inventory-service cart-service order-service payment-service'
        // Docker network the test containers join. Must be reachable from this agent
        // (the project's Jenkins container is attached to it).
        CI_NETWORK   = "${env.CI_NETWORK ?: 'shopsphere-network'}"
        MAVEN_OPTS   = '-Dmaven.repo.local=/var/jenkins_home/.m2/repository'
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm
                script {
                    env.GIT_SHORT = sh(returnStdout: true, script: 'git rev-parse --short=7 HEAD').trim()
                    env.IMAGE_TAG = env.GIT_SHORT
                }
                sh 'git log -1 --pretty=format:"Commit: %h%nAuthor: %an%nDate:   %ad%nSubject: %s%n"'
                echo "Branch: ${env.BRANCH_NAME ?: env.GIT_BRANCH ?: 'n/a'}  Change: ${env.CHANGE_ID ? 'PR #' + env.CHANGE_ID : 'none'}"
            }
        }

        stage('Backend Build and Tests') {
            environment {
                // The tests run in this container, but their containers are its siblings on the same Docker.
                TESTCONTAINERS_HOST_OVERRIDE = 'host.docker.internal'
            }
            steps {
                dir(env.BACKEND_DIR) {
                    // Three modules at the same time. --fail-at-end: one broken service does not hide the results of the others.
                    sh 'mvn -B -ntp -T3 --fail-at-end verify'
                }
            }
            post {
                always {
                    junit testResults: "${env.BACKEND_DIR}/*/target/surefire-reports/*.xml", allowEmptyResults: true
                }
            }
        }

        stage('Frontend Build') {
            steps {
                dir(env.FRONTEND_DIR) {
                    sh '''
                        if [ -f package-lock.json ]; then npm ci; else npm install; fi
                        npm run build
                    '''
                }
            }
        }

        stage('Frontend Tests') {
            steps {
                dir(env.FRONTEND_DIR) {
                    // Runs the tests only if a "test" script exists.
                    sh '''
                        if node -e "process.exit(require('./package.json').scripts?.test ? 0 : 1)"; then
                            npm test
                        else
                            echo "No frontend tests configured (no \\"test\\" script in package.json); skipping."
                        fi
                    '''
                }
            }
        }

        stage('AMS Frontend') {
            steps {
                dir('frontend/ams-web') {
                    sh 'npm ci && npm run build && npm test'
                }
            }
        }

        stage('AMS Tests') {
            steps {
                script {
                    // Unique, filesystem/DNS-safe id for this build's test containers.
                    env.CI_ID = sh(returnStdout: true,
                        script: 'printf "%s" "ci-$BUILD_TAG" | tr -c "A-Za-z0-9_.-" "-" | cut -c1-48').trim()
                    env.CI_DB_PASSWORD = sh(returnStdout: true, script: 'cat /proc/sys/kernel/random/uuid').trim()
                }
                // Python runs inside the test image, so the agent does not need it.
                sh '''
                    docker run -d --name "$CI_ID-redis" --network "$CI_NETWORK" redis:7-alpine
                    docker run -d --name "$CI_ID-ams-pg" --network "$CI_NETWORK" \
                        -e POSTGRES_DB=ams -e POSTGRES_USER=ams -e POSTGRES_PASSWORD="$CI_DB_PASSWORD" \
                        postgres:16-alpine
                    for i in $(seq 1 30); do
                        docker exec "$CI_ID-ams-pg" pg_isready -h localhost -U ams >/dev/null 2>&1 && break
                        sleep 2
                    done
                    docker build --target test -t "ams-api-test:$IMAGE_TAG" ai/ams-api
                    docker run --rm --network "$CI_NETWORK" \
                        -e TEST_DATABASE_URL="postgresql+psycopg://ams:$CI_DB_PASSWORD@$CI_ID-ams-pg:5432/ams" \
                        -e TEST_REDIS_URL="redis://$CI_ID-redis:6379/1" \
                        "ams-api-test:$IMAGE_TAG"

                    # The AI backend. OpenAI is simulated, so no key is needed.
                    docker run -d --name "$CI_ID-ams-ai-pg" --network "$CI_NETWORK" \
                        -e POSTGRES_DB=ams_ai -e POSTGRES_USER=ams_ai -e POSTGRES_PASSWORD="$CI_DB_PASSWORD" \
                        pgvector/pgvector:1.0.0-pg16
                    for i in $(seq 1 30); do
                        docker exec "$CI_ID-ams-ai-pg" pg_isready -h localhost -U ams_ai >/dev/null 2>&1 && break
                        sleep 2
                    done
                    docker build --target test -t "ams-ai-test:$IMAGE_TAG" ai/ams-agents
                    docker run --rm --network "$CI_NETWORK" \
                        -e TEST_DATABASE_URL="postgresql://ams_ai:$CI_DB_PASSWORD@$CI_ID-ams-ai-pg:5432/ams_ai" \
                        "ams-ai-test:$IMAGE_TAG"
                '''
            }
        }

        stage('AI Evaluation') {
            steps {
                // The part that is free: guardrails and search. The agents themselves need a real model,
                // which costs money, so a person starts Jenkinsfile.evaluation for them (P15-T08).
                sh '''
                    docker run --rm "ams-ai-test:$IMAGE_TAG" python -m evals.security
                    docker run --rm --network "$CI_NETWORK" \
                        -e TEST_DATABASE_URL="postgresql://ams_ai:$CI_DB_PASSWORD@$CI_ID-ams-ai-pg:5432/ams_ai" \
                        "ams-ai-test:$IMAGE_TAG" python -m evals.retrieval --only-words
                '''
            }
        }

        stage('Terraform') {
            steps {
                // Building the image checks the code with a simulated AWS (P14-T08). Nothing is deployed.
                sh 'docker build -f infrastructure/terraform/Dockerfile infrastructure'
            }
        }

        stage('Docker Build') {
            steps {
                // The services of the shop. Docker Compose builds the other images. All services share the same
                // first stage, so Maven runs only once.
                sh '''
                    for service in $SERVICES; do
                        docker build --pull --build-arg "SERVICE=$service" -t "shopsphere-$service:$IMAGE_TAG" "$BACKEND_DIR"
                    done
                '''
            }
        }

        stage('Image Scan') {
            steps {
                // Fails for critical security holes that have a fix. Exceptions need a reason in .trivyignore (P15-T01).
                // The file comes through stdin, because a sibling container cannot see this workspace.
                sh '''
                    for service in $SERVICES; do
                        docker run --rm -i -v /var/run/docker.sock:/var/run/docker.sock -v trivy-cache:/root/.cache \
                            --entrypoint sh aquasec/trivy:0.77.0 -c \
                            "cat > /tmp/ignore && trivy image --quiet --scanners vuln --severity CRITICAL --ignore-unfixed \
                                --ignorefile /tmp/ignore --exit-code 1 shopsphere-$service:$IMAGE_TAG" < .trivyignore
                    done
                '''
            }
        }

        stage('Pipeline Summary') {
            steps {
                echo "Build #${env.BUILD_NUMBER} OK: the images of all services have the tag ${env.IMAGE_TAG} (not pushed). " +
                     "Test results: 'Test Result' on the build page."
            }
        }
    }

    post {
        failure {
            echo "Build #${env.BUILD_NUMBER} FAILED. See the failing stage above; test reports: 'Test Result' on the build page."
        }
        always {
            // "always" runs before "success"/"failure", so archive here, before the workspace is cleaned.
            script {
                if (currentBuild.currentResult == 'SUCCESS') {
                    archiveArtifacts artifacts: "${env.BACKEND_DIR}/*/target/*.jar", fingerprint: true, allowEmptyArchive: true
                }
            }
            // Remove this build's throwaway test containers (no-op if they were never started).
            sh '''
                if [ -n "${CI_ID:-}" ]; then
                    docker rm -f "$CI_ID-redis" "$CI_ID-ams-pg" "$CI_ID-ams-ai-pg" >/dev/null 2>&1 || true
                fi
            '''
            cleanWs(deleteDirs: true, notFailBuild: true)
        }
    }
}
