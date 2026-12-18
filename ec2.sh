#!/usr/bin/env bash
set -euo pipefail

if [[ $# -lt 3 || ( "$1" != stage && "$1" != run ) ]]; then
    echo "Usage: bash ec2.sh stage|run BUCKET REGION [prototype arguments]" >&2
    exit 2
fi

action=$1
bucket=$2
region=$3
shift 3
root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
cd "$root"
mkdir -p data/raw
archives=()
for year in 2022 2023; do
    for quarter in 1 2 3 4; do
        name="data_Q${quarter}_${year}.zip"
        file="data/raw/$name"
        key="s3://$bucket/raw/backblaze/$name"
        archives+=("$file")
        if [[ "$action" == stage ]]; then
            if [[ ! -f "$file" ]]; then
                curl --fail --location --retry 4 --output "$file.partial" \
                    "https://f001.backblazeb2.com/file/Backblaze-Hard-Drive-Data/$name"
                mv -- "$file.partial" "$file"
            fi
            aws s3 cp "$file" "$key" --region "$region" --only-show-errors
        else
            aws s3 cp "$key" "$file.partial" --region "$region" --only-show-errors
            mv -- "$file.partial" "$file"
        fi
    done
done

if [[ "$action" == stage ]]; then
    exit 0
fi

token=$(curl -fsS --noproxy '*' --max-time 5 -X PUT \
    -H 'X-aws-ec2-metadata-token-ttl-seconds: 60' http://169.254.169.254/latest/api/token)
metadata() {
    curl -fsS --noproxy '*' --max-time 5 -H "X-aws-ec2-metadata-token: $token" \
        "http://169.254.169.254/latest/meta-data/$1"
}
actual_region=$(metadata placement/region)
if [[ "$actual_region" != "$region" ]]; then
    echo "Expected region $region but EC2 reports $actual_region" >&2
    exit 1
fi
run=$(date -u +%Y%m%dT%H%M%SZ)
output="runs/$run"
mkdir "$output" -p
{
    printf 'UTC start: %s\n' "$(date -u --iso-8601=seconds)"
    printf 'EC2: %s (%s)\n' "$(metadata instance-id)" "$(metadata instance-type)"
    printf 'Region: %s\n' "$actual_region"
    printf 'Input: s3://%s/raw/backblaze/\n' "$bucket"
    printf 'Output: s3://%s/processed/ & s3://%s/results/\n' "$bucket" "$bucket"
    sha256sum prototype.py requirements.txt
    /usr/bin/time -v .venv/bin/python -u prototype.py "${archives[@]}" "$@" --s3-bucket "$bucket" --aws-region "$region" --output "$output"
    .venv/bin/python plot_results.py "$output/metrics.json"
    printf 'UTC finish: %s\n' "$(date -u --iso-8601=seconds)"
} 2>&1 | tee "$output/execution.log"

aws s3 cp "$output/" "s3://$bucket/results/$run/" --recursive --region "$region" --only-show-errors
