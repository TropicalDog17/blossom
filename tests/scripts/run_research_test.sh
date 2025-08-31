#!/bin/bash

# Activate virtual environment
source .venv/bin/activate

# Run the actual research command
echo "Running research command..."
./blossom.py research --yes "What are the current best practices and emerging patterns in microservices architecture, particularly focusing on service mesh implementations and distributed tracing?"

# Run the test script
echo -e "\nRunning tests..."
python -m pytest tests/scripts/test_research.py -v
