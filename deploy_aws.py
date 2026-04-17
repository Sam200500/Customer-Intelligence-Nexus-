"""
AWS Deployment Configuration for Customer Intelligence Nexus

Deploy to AWS ECS, AppRunner, or Elastic Beanstalk
"""

# AWS ECS Task Definition Template
ECS_TASK_DEFINITION = {
    "family": "customer-intelligence-nexus",
    "taskRoleArn": "arn:aws:iam::ACCOUNT_ID:role/ecsTaskRole",
    "executionRoleArn": "arn:aws:iam::ACCOUNT_ID:role/ecsTaskExecutionRole",
    "networkMode": "awsvpc",
    "cpu": "512",
    "memory": "1024",
    "requiresCompatibilities": ["FARGATE"],
    "containerDefinitions": [
        {
            "name": "nexus-dashboard",
            "image": "ACCOUNT_ID.dkr.ecr.REGION.amazonaws.com/nexus-intelligence:latest",
            "portMappings": [
                {
                    "containerPort": 8501,
                    "hostPort": 8501,
                    "protocol": "tcp"
                }
            ],
            "environment": [
                {
                    "name": "PYTHONUNBUFFERED",
                    "value": "1"
                }
            ],
            "secrets": [
                {
                    "name": "OPENAI_API_KEY",
                    "valueFrom": "arn:aws:secretsmanager:REGION:ACCOUNT_ID:secret:openai-api-key"
                }
            ],
            "logConfiguration": {
                "logDriver": "awslogs",
                "options": {
                    "awslogs-group": "/ecs/nexus-dashboard",
                    "awslogs-region": "REGION",
                    "awslogs-stream-prefix": "ecs"
                }
            },
            "healthCheck": {
                "command": ["CMD-SHELL", "curl -f http://localhost:8501/_stcore/health || exit 1"],
                "interval": 30,
                "timeout": 5,
                "retries": 3,
                "startPeriod": 60
            }
        }
    ]
}

# AWS ECR Push Commands
ECR_PUSH_COMMANDS = """
# Authenticate Docker to ECR
aws ecr get-login-password --region REGION | docker login --username AWS --password-stdin ACCOUNT_ID.dkr.ecr.REGION.amazonaws.com

# Create ECR repository
aws ecr create-repository --repository-name nexus-intelligence --region REGION

# Build and push image
docker build -t nexus-intelligence:latest .
docker tag nexus-intelligence:latest ACCOUNT_ID.dkr.ecr.REGION.amazonaws.com/nexus-intelligence:latest
docker push ACCOUNT_ID.dkr.ecr.REGION.amazonaws.com/nexus-intelligence:latest
"""

# AWS CloudFormation Template (Abbreviated)
CLOUDFORMATION_TEMPLATE = {
    "AWSTemplateFormatVersion": "2010-09-09",
    "Description": "Deploy Customer Intelligence Nexus on AWS",
    "Resources": {
        "NexusECSCluster": {
            "Type": "AWS::ECS::Cluster",
            "Properties": {
                "ClusterName": "nexus-intelligence-cluster"
            }
        },
        "NexusS3DataBucket": {
            "Type": "AWS::S3::Bucket",
            "Properties": {
                "BucketName": "nexus-intelligence-data-ACCOUNT_ID",
                "VersioningConfiguration": {
                    "Status": "Enabled"
                }
            }
        }
    },
    "Outputs": {
        "ClusterName": {
            "Value": {"Ref": "NexusECSCluster"}
        }
    }
}

# Deployment Instructions
DEPLOYMENT_GUIDE = """
## AWS Deployment Steps

### Prerequisites
1. AWS Account with permissions for ECR, ECS, CloudFormation
2. AWS CLI configured: `aws configure`
3. Docker installed locally
4. OpenAI API key in AWS Secrets Manager

### Step 1: Build and Push Docker Image
```bash
export REGION=us-east-1
export ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)

aws ecr get-login-password --region $REGION | docker login --username AWS --password-stdin $ACCOUNT_ID.dkr.ecr.$REGION.amazonaws.com
aws ecr create-repository --repository-name nexus-intelligence --region $REGION

docker build -t nexus-intelligence:latest .
docker tag nexus-intelligence:latest $ACCOUNT_ID.dkr.ecr.$REGION.amazonaws.com/nexus-intelligence:latest
docker push $ACCOUNT_ID.dkr.ecr.$REGION.amazonaws.com/nexus-intelligence:latest
```

### Step 2: Deploy to ECS
```bash
aws ecs register-task-definition --cli-input-json file://ecs-task-definition.json
aws ecs create-service --cluster nexus-cluster --service-name nexus-dashboard --task-definition nexus-dashboard:1 --desired-count 1 --launch-type FARGATE
```

### Step 3: Configure CloudFront CDN (Optional)
- Create CloudFront distribution pointing to ALB
- Enable caching for static assets
- Use custom domain: nexus-intelligence.io

### Step 4: Monitor & Scale
```bash
# View service
aws ecs describe-services --cluster nexus-cluster --services nexus-dashboard

# Scale service
aws ecs update-service --cluster nexus-cluster --service nexus-dashboard --desired-count 3

# View logs
aws logs tail /ecs/nexus-dashboard --follow
```

### Cost Estimation
- ECS Fargate: ~$25-50/month (512 CPU, 1GB RAM)
- S3 Data Storage: ~$1-10/month
- CloudWatch Logs: ~$0.50/month
- Total: ~$30-60/month

### Post-Deployment
1. Access dashboard: https://nexus-intelligence-alb-XXXXX.region.elb.amazonaws.com
2. Set custom domain via Route 53
3. Enable auto-scaling based on CPU/memory
4. Configure CloudWatch alarms
"""
