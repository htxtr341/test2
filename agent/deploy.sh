#!/bin/bash
# =============================================================================
# Bedrock AgentCore Deployment Script
# =============================================================================
# This script deploys the Strands Agent to Amazon Bedrock AgentCore.
# Prerequisites:
#   - AWS CLI configured with appropriate credentials
#   - Docker installed (for container deployment)
#   - pip install bedrock-agentcore-starter-toolkit
# =============================================================================

set -euo pipefail

# Configuration
PROJECT_NAME="${PROJECT_NAME:-ai-cost-advisor}"
ENVIRONMENT="${ENVIRONMENT:-dev}"
AWS_REGION="${AWS_REGION:-us-west-2}"
AWS_ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
ECR_REPO="${AWS_ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com/${PROJECT_NAME}-${ENVIRONMENT}-agent"

echo "============================================"
echo " Bedrock AgentCore Deployment"
echo "============================================"
echo "Project:     ${PROJECT_NAME}"
echo "Environment: ${ENVIRONMENT}"
echo "Region:      ${AWS_REGION}"
echo "Account:     ${AWS_ACCOUNT_ID}"
echo "============================================"

# ---------------------------------------------------------------------------
# Option 1: Direct Code Deploy (Recommended for development)
# ---------------------------------------------------------------------------
deploy_direct() {
    echo ""
    echo "[1/2] Configuring AgentCore..."
    agentcore configure \
        --entrypoint agent.py \
        --region "${AWS_REGION}"

    echo ""
    echo "[2/2] Launching agent on AgentCore..."
    agentcore launch

    echo ""
    echo "Deployment complete! Use 'agentcore invoke' to test."
}

# ---------------------------------------------------------------------------
# Option 2: Container Deploy (Recommended for production)
# ---------------------------------------------------------------------------
deploy_container() {
    echo ""
    echo "[1/4] Logging into ECR..."
    aws ecr get-login-password --region "${AWS_REGION}" | \
        docker login --username AWS --password-stdin "${AWS_ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com"

    echo ""
    echo "[2/4] Building Docker image..."
    docker build -t "${PROJECT_NAME}-agent" .

    echo ""
    echo "[3/4] Tagging and pushing to ECR..."
    docker tag "${PROJECT_NAME}-agent:latest" "${ECR_REPO}:latest"
    docker push "${ECR_REPO}:latest"

    echo ""
    echo "[4/4] Deploying to AgentCore..."

    # Get the CloudFormation stack output for the execution role ARN
    ROLE_ARN=$(aws cloudformation describe-stacks \
        --stack-name "${PROJECT_NAME}-${ENVIRONMENT}" \
        --query "Stacks[0].Outputs[?OutputKey=='AgentCoreExecutionRoleArn'].OutputValue" \
        --output text \
        --region "${AWS_REGION}" 2>/dev/null || echo "")

    if [ -z "${ROLE_ARN}" ]; then
        echo "WARNING: Could not find AgentCore execution role from CloudFormation."
        echo "Please ensure the infrastructure stack is deployed first."
        echo "Using default role name..."
        ROLE_ARN="arn:aws:iam::${AWS_ACCOUNT_ID}:role/${PROJECT_NAME}-${ENVIRONMENT}-agentcore-role"
    fi

    # Create or update the AgentCore runtime
    aws bedrock-agentcore create-agent-runtime \
        --agent-runtime-name "${PROJECT_NAME}-${ENVIRONMENT}" \
        --agent-runtime-artifact "{\"containerConfiguration\": {\"containerUri\": \"${ECR_REPO}:latest\"}}" \
        --network-configuration '{"networkMode": "PUBLIC"}' \
        --role-arn "${ROLE_ARN}" \
        --region "${AWS_REGION}" 2>/dev/null || \
    aws bedrock-agentcore update-agent-runtime \
        --agent-runtime-name "${PROJECT_NAME}-${ENVIRONMENT}" \
        --agent-runtime-artifact "{\"containerConfiguration\": {\"containerUri\": \"${ECR_REPO}:latest\"}}" \
        --region "${AWS_REGION}"

    echo ""
    echo "Container deployment complete!"
}

# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
case "${1:-direct}" in
    direct)
        deploy_direct
        ;;
    container)
        deploy_container
        ;;
    *)
        echo "Usage: $0 [direct|container]"
        echo "  direct    - Direct code deploy (development)"
        echo "  container - Container deploy via ECR (production)"
        exit 1
        ;;
esac
