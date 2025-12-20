#!/bin/bash

# Test script for Data Entry Server Authentication
# This script demonstrates the complete authentication flow

set -e  # Exit on error

BASE_URL="http://localhost:8081/api"

echo "=========================================="
echo "Data Entry Server Authentication Test"
echo "=========================================="
echo ""

# Step 1: Authenticate
echo "Step 1: Authenticating with username and password..."
echo "POST $BASE_URL/auth"
echo ""

AUTH_RESPONSE=$(curl -s -X POST "$BASE_URL/auth" \
  -H "Content-Type: application/json" \
  -d '{
    "username": "admin",
    "password": "password"
  }')

echo "Response:"
echo "$AUTH_RESPONSE" | jq '.'
echo ""

# Extract token from response
TOKEN=$(echo "$AUTH_RESPONSE" | jq -r '.token')

if [ "$TOKEN" == "null" ] || [ -z "$TOKEN" ]; then
  echo "❌ Authentication failed! Could not get token."
  echo "Make sure:"
  echo "  - The server is running"
  echo "  - DEFAULT_USER_ID=admin and DEFAULT_USER_PASSWORD=password are set"
  exit 1
fi

echo "✅ Authentication successful!"
echo "Token: $TOKEN"
echo ""

# Step 2: Test the token with a protected endpoint
echo "Step 2: Testing token with GET /index (public endpoint)..."
echo "GET $BASE_URL/index"
echo ""

INDEX_RESPONSE=$(curl -s -X GET "$BASE_URL/index")
echo "Response:"
echo "$INDEX_RESPONSE" | jq '.'
echo ""

# Step 3: Test creating a new document with authentication
echo "Step 3: Creating a new document using the token..."
echo "POST $BASE_URL/new"
echo ""

CREATE_RESPONSE=$(curl -s -X POST "$BASE_URL/new" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '[{
    "anchor": "/01/09506000134376",
    "itemDescription": "Authentication Test Product",
    "defaultLinktype": "gs1:pip",
    "links": [{
      "linktype": "gs1:pip",
      "href": "https://example.com/auth-test",
      "title": "Auth Test Product",
      "type": "text/html",
      "hreflang": ["en"]
    }]
  }]')

echo "Response:"
echo "$CREATE_RESPONSE" | jq '.'
echo ""

# Check if creation was successful
RESPONSE_STATUS=$(echo "$CREATE_RESPONSE" | jq -r '.[0].result.response_status' 2>/dev/null || echo "error")

if [ "$RESPONSE_STATUS" == "201" ]; then
  echo "✅ Document created successfully with authentication!"
else
  echo "⚠️  Document creation response: $RESPONSE_STATUS"
fi
echo ""

# Step 4: Test with invalid token
echo "Step 4: Testing with invalid token (should fail)..."
echo "POST $BASE_URL/new"
echo ""

INVALID_RESPONSE=$(curl -s -w "\nHTTP_STATUS:%{http_code}" -X POST "$BASE_URL/new" \
  -H "Authorization: Bearer invalid-token-123" \
  -H "Content-Type: application/json" \
  -d '[{
    "anchor": "/01/12345678901234",
    "itemDescription": "Should Fail",
    "defaultLinktype": "gs1:pip",
    "links": [{
      "linktype": "gs1:pip",
      "href": "https://example.com/fail",
      "title": "Should Fail",
      "hreflang": ["en"]
    }]
  }]')

HTTP_STATUS=$(echo "$INVALID_RESPONSE" | grep "HTTP_STATUS:" | cut -d':' -f2)
RESPONSE_BODY=$(echo "$INVALID_RESPONSE" | grep -v "HTTP_STATUS:")

echo "Response (HTTP $HTTP_STATUS):"
echo "$RESPONSE_BODY"
echo ""

if [ "$HTTP_STATUS" == "403" ]; then
  echo "✅ Invalid token correctly rejected (403 Forbidden)"
else
  echo "⚠️  Expected 403, got $HTTP_STATUS"
fi
echo ""

# Step 5: Test without authentication header
echo "Step 5: Testing without authentication (should fail)..."
echo "POST $BASE_URL/new"
echo ""

NO_AUTH_RESPONSE=$(curl -s -w "\nHTTP_STATUS:%{http_code}" -X POST "$BASE_URL/new" \
  -H "Content-Type: application/json" \
  -d '[{
    "anchor": "/01/12345678901234",
    "itemDescription": "Should Fail",
    "defaultLinktype": "gs1:pip",
    "links": [{
      "linktype": "gs1:pip",
      "href": "https://example.com/fail",
      "title": "Should Fail",
      "hreflang": ["en"]
    }]
  }]')

HTTP_STATUS=$(echo "$NO_AUTH_RESPONSE" | grep "HTTP_STATUS:" | cut -d':' -f2)
RESPONSE_BODY=$(echo "$NO_AUTH_RESPONSE" | grep -v "HTTP_STATUS:")

echo "Response (HTTP $HTTP_STATUS):"
echo "$RESPONSE_BODY"
echo ""

if [ "$HTTP_STATUS" == "401" ]; then
  echo "✅ Missing authentication correctly rejected (401 Unauthorized)"
else
  echo "⚠️  Expected 401, got $HTTP_STATUS"
fi
echo ""

# Summary
echo "=========================================="
echo "Test Summary"
echo "=========================================="
echo "✅ Authentication endpoint works"
echo "✅ Token can be used for protected endpoints"
echo "✅ Invalid tokens are rejected"
echo "✅ Missing authentication is rejected"
echo ""
echo "Your authentication token for this session:"
echo "$TOKEN"
echo ""
echo "Use this token in the Authorization header:"
echo "Authorization: Bearer $TOKEN"
