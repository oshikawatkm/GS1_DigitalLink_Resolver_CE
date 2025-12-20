# Authentication Guide

This document explains how to authenticate with the GS1 Digital Link Resolver Data Entry API.

## Overview

The Data Entry API uses Bearer token authentication to protect endpoints that modify data (create, update, delete operations). The authentication flow consists of two steps:

1. **Obtain a token** - Call the `/api/auth` endpoint with username and password
2. **Use the token** - Include the token in the `Authorization` header for protected endpoints

## Configuration

### Environment Variables

Set the following environment variables in your `.env` file:

```bash
# Authentication credentials
DEFAULT_USER_ID=admin
DEFAULT_USER_PASSWORD=your-secure-password

# Session token (returned after successful authentication)
SESSION_TOKEN=your-secret-token-here
```

**Important:** In production environments:
- Use strong, random passwords
- Keep credentials secure
- Never commit `.env` files to version control
- Consider using a secrets management system
- Rotate credentials regularly

## How to Authenticate

### Step 1: Obtain a Bearer Token

Send a POST request to `/api/auth` with your credentials:

**Request:**
```bash
curl -X POST http://localhost:8081/api/auth \
  -H "Content-Type: application/json" \
  -d '{
    "username": "admin",
    "password": "password"
  }'
```

**Response (200 OK):**
```json
{
  "token": "your-session-token-here",
  "token_type": "Bearer",
  "expires_in": null
}
```

**Error Response (401 Unauthorized):**
```json
{
  "message": "Invalid username or password"
}
```

### Step 2: Use the Token

Include the token in the `Authorization` header for all protected endpoints:

```bash
curl -X POST http://localhost:8081/api/new \
  -H "Authorization: Bearer your-session-token-here" \
  -H "Content-Type: application/json" \
  -d '[{
    "anchor": "/01/09506000134376",
    "itemDescription": "Product",
    "defaultLinktype": "gs1:pip",
    "links": [{
      "linktype": "gs1:pip",
      "href": "https://example.com/product",
      "title": "Product Info",
      "hreflang": ["en"]
    }]
  }]'
```

## Using Swagger UI

The Swagger UI (http://localhost:8081/api/docs) provides a convenient way to authenticate:

1. **Click the "Authorize" button** at the top right of the Swagger UI
2. **Two options:**

   **Option A: Get token first (recommended)**
   - First, use the `/api/auth` endpoint to get your token
   - Click "Authorize" button
   - Enter: `Bearer your-token-here`
   - Click "Authorize"

   **Option B: Direct authentication via Swagger**
   - Call POST `/api/auth` with your credentials
   - Copy the token from the response
   - Click "Authorize" button
   - Enter: `Bearer <copied-token>`
   - Click "Authorize"

3. **Test protected endpoints** - All subsequent requests will include the token automatically

## Protected Endpoints

The following endpoints require authentication:

- `POST /api/new` - Create new resolver data
- `GET /api/{anchor_ai_code}/{anchor_ai}` - Retrieve document
- `PUT /api/{anchor_ai_code}/{anchor_ai}` - Update document
- `DELETE /api/{anchor_ai_code}/{anchor_ai}` - Delete document

## Public Endpoints

The following endpoints do NOT require authentication:

- `GET /api/heartbeat` - Health check
- `POST /api/auth` - Authentication endpoint
- `GET /api/index` - List all documents

## Token Lifecycle

Currently, tokens:
- **Do not expire** - The token remains valid indefinitely
- **Are static** - The same token is returned for all successful authentications
- **Match SESSION_TOKEN** - The returned token is the value of the `SESSION_TOKEN` environment variable

### Future Enhancements

For production deployments, consider implementing:
- Token expiration (JWT with expiration time)
- Token refresh mechanism
- Multiple user accounts with different permissions
- Database-backed user management
- Password hashing (bcrypt, argon2)
- Rate limiting on authentication endpoint
- Audit logging of authentication attempts

## Security Best Practices

1. **Always use HTTPS in production** - Protects credentials and tokens in transit
2. **Use strong passwords** - Minimum 12 characters, mix of letters, numbers, symbols
3. **Store tokens securely** - Use secure storage on client side (not localStorage for sensitive apps)
4. **Don't log tokens** - Avoid logging tokens or credentials
5. **Rotate credentials regularly** - Change passwords and tokens periodically
6. **Monitor for suspicious activity** - Log authentication attempts and monitor for brute force attacks
7. **Use environment-specific credentials** - Different credentials for dev, staging, production

## Troubleshooting

### "Invalid username or password"
- Check that `DEFAULT_USER_ID` and `DEFAULT_USER_PASSWORD` environment variables are set correctly
- Verify you're sending the correct credentials
- Ensure the request body is valid JSON

### "Token is invalid"
- Verify the token matches the `SESSION_TOKEN` environment variable
- Check that you're including "Bearer " prefix in the Authorization header
- Ensure there are no extra spaces or newlines in the token

### "Missing Authorization Header"
- Make sure you're including the `Authorization` header
- Header format should be: `Authorization: Bearer <token>`
- Check for typos in the header name

## Example Workflow

Complete example of authenticating and creating a new product:

```bash
# 1. Authenticate and get token
TOKEN=$(curl -s -X POST http://localhost:8081/api/auth \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"password"}' \
  | jq -r '.token')

echo "Token: $TOKEN"

# 2. Use token to create a new product
curl -X POST http://localhost:8081/api/new \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '[{
    "anchor": "/01/09506000134376",
    "itemDescription": "Water Bottle 500ml",
    "defaultLinktype": "gs1:pip",
    "links": [{
      "linktype": "gs1:pip",
      "href": "https://example.com/products/water-bottle",
      "title": "Product Information",
      "type": "text/html",
      "hreflang": ["en"]
    }]
  }]'

# 3. Verify the product was created
curl -X GET http://localhost:8081/api/01/09506000134376 \
  -H "Authorization: Bearer $TOKEN"
```

## Support

For issues or questions:
- Check the API documentation at http://localhost:8081/api/docs
- Review the logs for error messages
- Consult the main README.md for general setup instructions
