#!/bin/bash
# Test script to retrieve all registered documents
# Usage: ./test_get_all_endpoint.sh

echo "Testing GET /all endpoint..."
echo ""

curl --location 'http://localhost:8080/all' \
--header 'Accept: application/json' | jq '.'

echo ""
echo "Test completed."
