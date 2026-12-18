#!/usr/bin/env bash
# ==============================================================================
# CS489 Phase 2 — One-Command AWS Academy Live Infrastructure & Demo Deployer
# ==============================================================================
# Run from AWS CloudShell (after git clone or uploading the repo folder):
#   bash deploy_aws_demo.sh
#
# Automatically detects AWS Academy LabInstanceProfile & LabRole, deploys the
# CloudFormation stack (Multi-AZ VPC, Public/Private Subnets, NAT, S3 Gateway
# Endpoint, Private S3 Bucket with Versioning & Lifecycle, ALB, Auto Scaling
# Group across us-east-1a & us-east-1b, AWS Lambda, CloudWatch Dashboard &
# Alarms), seeds the trained LightGBM models & sample SMART batch to S3, runs
# an end-to-end Lambda invocation and Multi-AZ ALB verification test, and prints
# all live URLs ready for the discussion!
# ==============================================================================
set -euo pipefail

ROOT_DIR=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
cd "$ROOT_DIR"

STACK_NAME="${STACK_NAME:-cs489-phase2-stack}"
REGION="${AWS_REGION:-$(aws configure get region 2>/dev/null || echo us-east-1)}"
REGION="${REGION:-us-east-1}"
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
BUCKET_NAME="${BUCKET_NAME:-cs489-phase2-diskpred-${ACCOUNT_ID}-${REGION}}"

echo "=== [1/5] Detecting AWS Academy IAM Instance Profile & Lambda Role ==="
PROFILE_NAME=$(aws iam list-instance-profiles --query "InstanceProfiles[?InstanceProfileName=='LabInstanceProfile'].InstanceProfileName | [0]" --output text 2>/dev/null || echo "None")
if [[ "$PROFILE_NAME" == "None" || -z "$PROFILE_NAME" ]]; then
  PROFILE_NAME=$(aws iam list-instance-profiles --query "InstanceProfiles[0].InstanceProfileName" --output text 2>/dev/null || echo "LabInstanceProfile")
fi

LAMBDA_ROLE_ARN=$(aws iam get-role --role-name LabRole --query "Role.Arn" --output text 2>/dev/null || echo "NONE")
if [[ "$LAMBDA_ROLE_ARN" == "NONE" || -z "$LAMBDA_ROLE_ARN" ]]; then
  LAMBDA_ROLE_ARN=$(aws iam list-roles --query "Roles[?contains(RoleName, 'LabRole')].Arn | [0]" --output text 2>/dev/null || echo "NONE")
  [[ "$LAMBDA_ROLE_ARN" == "None" || -z "$LAMBDA_ROLE_ARN" ]] && LAMBDA_ROLE_ARN="NONE"
fi

echo "  Account ID            : $ACCOUNT_ID"
echo "  Region                : $REGION"
echo "  Target S3 Bucket      : $BUCKET_NAME"
echo "  EC2 Instance Profile  : $PROFILE_NAME"
echo "  Lambda Execution Role : $LAMBDA_ROLE_ARN"

echo ""
echo "=== [2/5] Deploying CloudFormation Stack ($STACK_NAME) ==="
aws cloudformation deploy \
  --region "$REGION" \
  --stack-name "$STACK_NAME" \
  --template-file "$ROOT_DIR/cloudformation.yaml" \
  --parameter-overrides \
      DataBucketName="$BUCKET_NAME" \
      IamInstanceProfileName="$PROFILE_NAME" \
      LambdaExecutionRoleArn="$LAMBDA_ROLE_ARN" \
  --no-fail-on-empty-changeset

echo ""
echo "=== [3/5] Populating S3 Layout (raw/, processed/, results/, code/) ==="
EVIDENCE_DIR="$ROOT_DIR/runs/aws-2026-12-10/cs489-evidence"
for h in 7 30; do
  for f in metrics.json comparison.png execution.log snapshot_unweighted.txt snapshot_weighted.txt temporal_unweighted.txt temporal_weighted.txt; do
    if [[ -f "$EVIDENCE_DIR/experiments/raw-${h}d/$f" ]]; then
      aws s3 cp "$EVIDENCE_DIR/experiments/raw-${h}d/$f" "s3://$BUCKET_NAME/results/raw-${h}d/$f" --region "$REGION" --only-show-errors
    fi
  done
done

# Upload local processed benchmark splits into processed/ so raw/processed/results layout is visible in Console
if [[ -d "$ROOT_DIR/runs/local-intact" ]]; then
  for split_file in train.csv.gz validation.csv.gz test.csv.gz; do
    if [[ -f "$ROOT_DIR/runs/local-intact/$split_file" ]]; then
      aws s3 cp "$ROOT_DIR/runs/local-intact/$split_file" "s3://$BUCKET_NAME/processed/derivative-intact/$split_file" --region "$REGION" --only-show-errors
    fi
  done
fi

# Upload application code last so EC2 ASG nodes start inference_app.py after models are ready in S3
aws s3 cp "$ROOT_DIR/prototype.py" "s3://$BUCKET_NAME/code/prototype.py" --region "$REGION"
aws s3 cp "$ROOT_DIR/lambda_handler.py" "s3://$BUCKET_NAME/code/lambda_handler.py" --region "$REGION"
aws s3 cp "$ROOT_DIR/inference_app.py" "s3://$BUCKET_NAME/code/inference_app.py" --region "$REGION"

cat <<'JSONEOF' > /tmp/sample_smart_batch.json
{
  "batch_date": "2023-11-15",
  "cohort": "ST4000DM000",
  "drives": [
    {
      "serial_number": "Z304H8K2",
      "model": "ST4000DM000",
      "features": {
        "smart_5_raw": 0, "smart_9_raw": 28450, "smart_187_raw": 0, "smart_188_raw": 0,
        "smart_194_raw": 24, "smart_197_raw": 0, "smart_198_raw": 0,
        "smart_5_raw_delta_1d": 0, "smart_9_raw_delta_1d": 24, "smart_187_raw_delta_1d": 0,
        "smart_188_raw_delta_1d": 0, "smart_194_raw_delta_1d": 0, "smart_197_raw_delta_1d": 0, "smart_198_raw_delta_1d": 0,
        "smart_5_raw_delta_7d": 0, "smart_9_raw_delta_7d": 168, "smart_187_raw_delta_7d": 0,
        "smart_188_raw_delta_7d": 0, "smart_194_raw_delta_7d": 0, "smart_197_raw_delta_7d": 0, "smart_198_raw_delta_7d": 0
      }
    },
    {
      "serial_number": "S3019X7F",
      "model": "ST4000DM000",
      "features": {
        "smart_5_raw": 184, "smart_9_raw": 46820, "smart_187_raw": 26, "smart_188_raw": 2,
        "smart_194_raw": 31, "smart_197_raw": 48, "smart_198_raw": 48,
        "smart_5_raw_delta_1d": 32, "smart_9_raw_delta_1d": 24, "smart_187_raw_delta_1d": 7,
        "smart_188_raw_delta_1d": 1, "smart_194_raw_delta_1d": 1, "smart_197_raw_delta_1d": 16, "smart_198_raw_delta_1d": 16,
        "smart_5_raw_delta_7d": 144, "smart_9_raw_delta_7d": 168, "smart_187_raw_delta_7d": 24,
        "smart_188_raw_delta_7d": 2, "smart_194_raw_delta_7d": 2, "smart_197_raw_delta_7d": 40, "smart_198_raw_delta_7d": 40
      }
    }
  ]
}
JSONEOF
aws s3 cp /tmp/sample_smart_batch.json "s3://$BUCKET_NAME/raw/incoming/sample_smart_batch.json" --region "$REGION"
aws s3 cp "$EVIDENCE_DIR/raw-objects.json" "s3://$BUCKET_NAME/raw/backblaze/audited_manifest_2022_2023.json" --region "$REGION"

echo ""
echo "=== [4/5] Invoking Serverless AWS Lambda Batch Evaluator ==="
if [[ "$LAMBDA_ROLE_ARN" != "NONE" ]]; then
  LAMBDA_NAME=$(aws cloudformation describe-stacks --region "$REGION" --stack-name "$STACK_NAME" \
    --query "Stacks[0].Outputs[?OutputKey=='LambdaFunctionName'].OutputValue | [0]" --output text)
  aws lambda invoke \
    --region "$REGION" \
    --function-name "$LAMBDA_NAME" \
    --cli-binary-format raw-in-base64-out \
    --payload "{\"bucket\":\"$BUCKET_NAME\",\"input_key\":\"raw/incoming/sample_smart_batch.json\"}" \
    /tmp/lambda_response.json >/dev/null
  cat /tmp/lambda_response.json
  echo ""
fi

ALB_URL=$(aws cloudformation describe-stacks --region "$REGION" --stack-name "$STACK_NAME" \
  --query "Stacks[0].Outputs[?OutputKey=='AlbUrl'].OutputValue | [0]" --output text)

echo ""
echo "=== [5/5] Waiting for Multi-AZ Auto Scaling Targets & Running Live Load Check ==="
for attempt in $(seq 1 36); do
  HEALTH_JSON=$(curl -fsS --max-time 4 "$ALB_URL/health" 2>/dev/null || true)
  if echo "$HEALTH_JSON" | grep -q '"status": "healthy"'; then
    echo "  ALB Target Health: $HEALTH_JSON"
    break
  fi
  sleep 5
done
python3 "$ROOT_DIR/load_test.py" "$ALB_URL" --requests 24 --concurrency 4 || true

echo ""
echo "=============================================================================="
echo " CS489 LIVE DEMO READY!"
echo " Live ALB Web Dashboard : $ALB_URL"
echo " Private S3 Bucket      : s3://$BUCKET_NAME (raw/ , processed/ , results/)"
echo " CloudFormation Stack   : $STACK_NAME ($REGION)"
echo "=============================================================================="
