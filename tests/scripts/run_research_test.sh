#!/bin/bash

# Activate virtual environment
source venv/bin/activate

# Run the actual research command
echo "Running research command..."
./blossom.py research --yes "What is Bittensor's consensus mechanism?"
