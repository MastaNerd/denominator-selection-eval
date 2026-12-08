#!/bin/bash
set -e

pip install --quiet --break-system-packages \
  pytest==8.4.1 \
  pytest-json-ctrf==0.3.5 \
  pandas==2.2.3 \
  numpy==1.26.4 \
  scipy==1.14.1

mkdir -p /logs/verifier

pytest --ctrf /logs/verifier/ctrf.json /tests/test_outputs.py -rA -v \
  2>&1 | tee /logs/verifier/test-stdout.txt
PYTEST_EXIT_CODE=${PIPESTATUS[0]}

if [ "$PYTEST_EXIT_CODE" -eq 0 ]; then
  echo 1 > /logs/verifier/reward.txt
  echo '{"reward": 1.0}' > /logs/verifier/reward.json
else
  echo 0 > /logs/verifier/reward.txt
  echo '{"reward": 0.0}' > /logs/verifier/reward.json
fi

exit 0
