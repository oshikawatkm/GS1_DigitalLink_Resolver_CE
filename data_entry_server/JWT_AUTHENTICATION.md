# JWT Authentication Guide

This document explains the JWT (JSON Web Token) based authentication system used in the GS1 Digital Link Resolver Data Entry API.

## Overview

The Data Entry API uses **JWT (JSON Web Token)** authentication to protect endpoints that modify data. JWT is an industry-standard method for securely representing claims between two parties.

### Why JWT?

- **Stateless:** No need to store sessions on the server
- **Secure:** Cryptographically signed tokens prevent tampering
- **Expiring:** Tokens automatically expire after a configured time
- **Standard:** Widely supported by libraries and tools
- **Self-contained:** Contains all necessary information about the user

## How It Works

```
┌─────────┐                  ┌──────────────┐                 ┌─────────┐
│ Client  │                  │ Data Entry   │                 │Database │
│         │                  │    API       │                 │         │
└────┬────┘                  └──────┬───────┘                 └────┬────┘
     │                              │                               │
     │ 1. POST /api/auth            │                               │
     │    {username, password}      │                               │
     ├─────────────────────────────>│                               │
     │                              │                               │
     │                              │ 2. Verify credentials         │
     │                              │                               │
     │ 3. Return JWT token          │                               │
     │<─────────────────────────────┤                               │
     │                              │                               │
     │ 4. POST /api/new             │                               │
     │    Authorization: Bearer JWT │                               │
     ├─────────────────────────────>│                               │
     │                              │                               │
     │                              │ 5. Verify JWT signature       │
     │                              │    and expiration             │
     │                              │                               │
     │                              │ 6. Process request            │
     │                              ├──────────────────────────────>│
     │                              │<──────────────────────────────┤
     │ 7. Return response           │                               │
     │<─────────────────────────────┤                               │
     │                              │                               │
```

## Configuration

### Environment Variables

Set these variables in your `.env` file or docker-compose configuration:

```bash
# Required - Secret key for signing JWT tokens
JWT_SECRET_KEY=your-super-secret-jwt-key-min-32-characters

# Optional - Token expiration time in hours (default: 24)
JWT_EXPIRATION_HOURS=24

# User credentials
DEFAULT_USER_ID=admin
DEFAULT_USER_PASSWORD=your-secure-password
```

### Generating a Strong Secret Key

**Using OpenSSL:**
```bash
openssl rand -base64 32
```

**Using Python:**
```bash
python3 -c "import secrets; print(secrets.token_urlsafe(32))"
```

**Using Node.js:**
```bash
node -e "console.log(require('crypto').randomBytes(32).toString('base64'))"
```

## Authentication Flow

### Step 1: Obtain a JWT Token

**Request:**
```bash
curl -X POST http://localhost:8081/api/auth \
  -H "Content-Type: application/json" \
  -d '{
    "username": "admin",
    "password": "password"
  }'
```

**Response:**
```json
{
  "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJhZG1pbiIsImlhdCI6MTYxMjM0NTY3OCwiZXhwIjoxNjEyNDMyMDc4fQ.signature-here",
  "token_type": "Bearer",
  "expires_in": 86400,
  "expires_at": "2025-12-21T16:30:00Z"
}
```

**Token Claims:**
- `sub` (subject): Username
- `iat` (issued at): When the token was created
- `exp` (expiration): When the token expires

### Step 2: Use the Token

Include the JWT token in the Authorization header for protected endpoints:

```bash
curl -X POST http://localhost:8081/api/new \
  -H "Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..." \
  -H "Content-Type: application/json" \
  -d '[{...}]'
```

### Step 3: Token Expiration

When a token expires (after `JWT_EXPIRATION_HOURS`), you'll receive a 403 error:

```json
{
  "message": "Token has expired"
}
```

Simply obtain a new token by calling POST /api/auth again.

## JWT Token Structure

A JWT token consists of three parts separated by dots:

```
header.payload.signature
```

### Header
```json
{
  "alg": "HS256",
  "typ": "JWT"
}
```

### Payload
```json
{
  "sub": "admin",
  "iat": 1612345678,
  "exp": 1612432078
}
```

### Signature
The signature is created by:
```
HMACSHA256(
  base64UrlEncode(header) + "." + base64UrlEncode(payload),
  JWT_SECRET_KEY
)
```

## Security Best Practices

### 1. Protect Your Secret Key

```bash
# Generate a strong secret key
JWT_SECRET_KEY=$(openssl rand -base64 32)

# Add to .env file (never commit this!)
echo "JWT_SECRET_KEY=$JWT_SECRET_KEY" >> .env

# Ensure .env is in .gitignore
echo ".env" >> .gitignore
```

### 2. Use HTTPS

Always use HTTPS in production to prevent token interception:
```
# Good
https://api.example.com/api/auth

# Bad (tokens can be intercepted!)
http://api.example.com/api/auth
```

### 3. Token Storage

**On the client side:**
- ✅ Store in memory (most secure, but lost on refresh)
- ✅ HttpOnly cookies (secure, survives refresh)
- ⚠️ localStorage (vulnerable to XSS, but survives refresh)
- ❌ Never store in URLs or query parameters

### 4. Monitor Token Expiration

Check the `expires_in` and `expires_at` fields to know when to refresh:

```javascript
const response = await fetch('/api/auth', {
  method: 'POST',
  body: JSON.stringify({ username, password })
});

const { token, expires_in } = await response.json();

// Refresh token before it expires
setTimeout(() => {
  refreshToken();
}, (expires_in - 300) * 1000); // Refresh 5 minutes before expiry
```

### 5. Rotate Credentials

- Change `JWT_SECRET_KEY` periodically (e.g., every 90 days)
- Update user passwords regularly
- Use different keys for development, staging, and production

## Using JWT with Swagger UI

1. **Navigate to Swagger UI:**
   ```
   http://localhost:8081/api/docs
   ```

2. **Obtain a token:**
   - Expand POST /api/auth
   - Click "Try it out"
   - Enter username and password
   - Click "Execute"
   - Copy the token from the response

3. **Authorize:**
   - Click the "Authorize" button (top right)
   - Enter: `Bearer <your-token>`
   - Click "Authorize"

4. **Make requests:**
   - All protected endpoints will now include the token automatically

## Troubleshooting

### "JWT_SECRET_KEY environment variable is not set"

**Solution:** Set the JWT_SECRET_KEY in your .env file:
```bash
echo "JWT_SECRET_KEY=$(openssl rand -base64 32)" >> .env
docker-compose restart data-entry-service
```

### "Token has expired"

**Solution:** Obtain a new token:
```bash
curl -X POST http://localhost:8081/api/auth \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"password"}'
```

### "Invalid token"

**Possible causes:**
1. Token was modified
2. JWT_SECRET_KEY changed after token was issued
3. Token is malformed

**Solution:** Obtain a new token.

### Token validates but request fails

**Check:**
1. Authorization header format: `Authorization: Bearer <token>`
2. No extra spaces or newlines in the token
3. Token is not expired (`expires_at` hasn't passed)

## Advanced Usage

### Custom Token Expiration

Set different expiration times for different environments:

```bash
# Development: 7 days
JWT_EXPIRATION_HOURS=168

# Production: 1 hour
JWT_EXPIRATION_HOURS=1
```

### Programmatic Token Verification

Using the Python JWT utilities:

```python
from jwt_utils import verify_jwt_token, get_token_expiration_info

# Verify token
is_valid, payload, error = verify_jwt_token(token)
if is_valid:
    username = payload['sub']
    print(f"Token valid for user: {username}")
else:
    print(f"Token invalid: {error}")

# Check expiration
info = get_token_expiration_info(token)
if info and not info['is_expired']:
    print(f"Token expires in {info['time_until_expiration']} seconds")
```

## Migration from SESSION_TOKEN

If you're upgrading from the old SESSION_TOKEN system:

1. **Update environment variables:**
   ```bash
   # Old (remove)
   SESSION_TOKEN=secret

   # New (add)
   JWT_SECRET_KEY=$(openssl rand -base64 32)
   JWT_EXPIRATION_HOURS=24
   ```

2. **Rebuild containers:**
   ```bash
   docker-compose down
   docker-compose build data-entry-service
   docker-compose up -d
   ```

3. **Update clients:**
   - Remove hardcoded SESSION_TOKEN
   - Implement token refresh logic
   - Handle token expiration gracefully

## API Reference

### POST /api/auth

**Request:**
```json
{
  "username": "string",
  "password": "string"
}
```

**Response (200 OK):**
```json
{
  "token": "string (JWT)",
  "token_type": "Bearer",
  "expires_in": "integer (seconds)",
  "expires_at": "string (ISO 8601)"
}
```

**Error Responses:**
- `400`: Missing username or password
- `401`: Invalid credentials
- `500`: Server error (e.g., JWT_SECRET_KEY not set)

## Support

For issues or questions:
- Check the [main README](../README.md)
- Review the [Configuration Guide](../CONFIGURATION.md)
- Consult the API documentation at http://localhost:8081/api/docs
