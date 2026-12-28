#!/bin/sh
# wait_live.sh NAME : waits until the Kaggle worker has uploaded the finished run NAME, then stores it in results/NAME
export PYTHONUTF8=1
for i in $(seq 1 600); do
  .venv/Scripts/kaggle datasets files vidhaankhare/haq-out 2>/dev/null | grep -q "$1.run.json" && {
    rm -rf work/out-$1 && mkdir -p work/out-$1 && .venv/Scripts/kaggle datasets download vidhaankhare/haq-out -p work/out-$1 --unzip >/dev/null 2>&1
    mkdir -p "results/$1" && cp "work/out-$1/$1.jsonl" "results/$1/replies.jsonl" && cp "work/out-$1/$1.run.json" "results/$1/run.json" && cat "results/$1/run.json" && exit 0; }
  sleep 25
done
echo "gave up waiting for $1"; exit 1
