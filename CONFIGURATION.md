# Configuration Guide

This document explains how to configure the GS1 Digital Link Resolver using environment variables.

## Quick Start

1. **Copy the example environment file:**
   ```bash
   cp .env.example .env
   ```

2. **Edit the .env file with your values:**
   ```bash
   nano .env
   # or
   vi .env
   ```

3. **Start the services:**
   ```bash
   docker-compose up -d
   ```

## Environment Variables

### JWT Authentication Configuration

The Data Entry API uses JWT (JSON Web Token) based authentication for secure, stateless authentication.

#### JWT_SECRET_KEY (REQUIRED)
- **Description:** Secret key used to sign and verify JWT tokens
- **Default:** None - **MUST be set**
- **Used by:** data-entry-service
- **Minimum length:** 32 characters recommended

**CRITICAL:** This must be kept secret and never committed to version control!
The application will fail to start if this is not set.

**How to generate:**
```bash
# Using OpenSSL
openssl rand -base64 32

# Using Python
python3 -c "import secrets; print(secrets.token_urlsafe(32))"

# Using Node.js
node -e "console.log(require('crypto').randomBytes(32).toString('base64'))"
```

#### JWT_EXPIRATION_HOURS
- **Description:** Number of hours before JWT tokens expire
- **Default:** `24` (if not set in .env)
- **Used by:** data-entry-service
- **Example:** `JWT_EXPIRATION_HOURS=24`

**Recommended values:**
- Development: 168 (7 days)
- Production: 1-24 (1-24 hours)

#### DEFAULT_USER_ID
- **Description:** Default username for authentication
- **Default:** `admin` (if not set in .env)
- **Used by:** data-entry-service
- **Example:** `DEFAULT_USER_ID=admin`

#### DEFAULT_USER_PASSWORD (REQUIRED)
- **Description:** Default password for authentication
- **Default:** None - **MUST be set**
- **Used by:** data-entry-service

**CRITICAL:** The application will fail to start if this is not set.
Use a strong password with at least 12 characters.

**JWT Authentication Flow:**
1. Users authenticate via `POST /api/auth` with username/password
2. The server generates and returns a JWT token
3. The token includes:
   - `sub`: Username
   - `iat`: Issued at timestamp
   - `exp`: Expiration timestamp
4. Users include this token in subsequent requests:
   - Standard: `Authorization: Bearer <jwt-token>`
   - Swagger UI: Just paste the token (without "Bearer ")
5. Tokens automatically expire after `JWT_EXPIRATION_HOURS`

### Database Configuration

The system uses two databases:
- **PostgreSQL** for the Data Entry Service (write operations)
- **MongoDB** for the Web Service (read operations)

#### PostgreSQL Configuration (Data Entry Service)

##### POSTGRES_HOST
- **Description:** PostgreSQL server hostname
- **Default:** `postgres-service` (for docker-compose)
- **Used by:** data-entry-service
- **Example:** `POSTGRES_HOST=postgres-service`

##### POSTGRES_PORT
- **Description:** PostgreSQL server port
- **Default:** `5432`
- **Used by:** data-entry-service
- **Example:** `POSTGRES_PORT=5432`

##### POSTGRES_DB
- **Description:** PostgreSQL database name
- **Default:** `resolver_ce`
- **Used by:** data-entry-service
- **Example:** `POSTGRES_DB=resolver_ce`

##### POSTGRES_USER
- **Description:** PostgreSQL username
- **Default:** `gs1resolver`
- **Used by:** data-entry-service
- **Example:** `POSTGRES_USER=gs1resolver`

##### POSTGRES_PASSWORD (REQUIRED)
- **Description:** PostgreSQL password
- **Default:** None - **MUST be set**
- **Used by:** data-entry-service, postgres-service

**CRITICAL:** The application will fail to start if this is not set.

**Note:** When using docker-compose, use the service name (`postgres-service`) as the hostname.

#### MongoDB Configuration (Web Service)

##### MONGO_PASSWORD (REQUIRED)
- **Description:** MongoDB password
- **Default:** None - **MUST be set**
- **Used by:** database-service

**CRITICAL:** The application will fail to start if this is not set.

##### MONGO_USERNAME
- **Description:** MongoDB username
- **Default:** `gs1resolver`
- **Used by:** database-service

**Note:** When using docker-compose, use the service name (`database-service`) as the hostname.

## Using .env with Docker Compose

Docker Compose automatically reads variables from the `.env` file in the same directory as `docker-compose.yml`.

### Variable Substitution

In `docker-compose.yml`, variables are referenced using:
- `${VARIABLE_NAME:-default_value}` - Use default if not set
- `${VARIABLE_NAME:?error_message}` - Fail with error if not set (for required variables)

```yaml
environment:
  # Required - will fail if not set
  - JWT_SECRET_KEY=${JWT_SECRET_KEY:?JWT_SECRET_KEY is required}
  - DEFAULT_USER_PASSWORD=${DEFAULT_USER_PASSWORD:?DEFAULT_USER_PASSWORD is required}
  - POSTGRES_PASSWORD=${POSTGRES_PASSWORD:?POSTGRES_PASSWORD is required}
  - MONGO_PASSWORD=${MONGO_PASSWORD:?MONGO_PASSWORD is required}
  # Optional - have defaults
  - JWT_EXPIRATION_HOURS=${JWT_EXPIRATION_HOURS:-24}
  - DEFAULT_USER_ID=${DEFAULT_USER_ID:-admin}
```

This means:
- Required variables will cause docker-compose to fail if not set
- Optional variables use the default value if not set

### Verifying Configuration

Check what values Docker Compose will use:

```bash
docker-compose config
```

This shows the resolved configuration with all environment variables substituted.

## Example .env File

```bash
# ============================================
# Required Configuration (MUST BE SET)
# ============================================

# Generate all required secrets with:
# for key in JWT_SECRET_KEY DEFAULT_USER_PASSWORD POSTGRES_PASSWORD MONGO_PASSWORD; do
#   echo "$key=$(openssl rand -base64 32)"
# done >> .env

# JWT Secret Key - Used to sign and verify JWT tokens
# Generate with: openssl rand -base64 32
JWT_SECRET_KEY=

# Default user password for authentication
# Generate with: openssl rand -base64 16
DEFAULT_USER_PASSWORD=

# Database passwords
# Generate with: openssl rand -base64 32
POSTGRES_PASSWORD=
MONGO_PASSWORD=

# ============================================
# Optional Configuration (have defaults)
# ============================================

# JWT token expiration time in hours (default: 24 hours)
JWT_EXPIRATION_HOURS=24

# Default username for authentication (default: admin)
DEFAULT_USER_ID=admin

# PostgreSQL Configuration
POSTGRES_HOST=postgres-service
POSTGRES_PORT=5432
POSTGRES_DB=resolver_ce
POSTGRES_USER=gs1resolver

# MongoDB Configuration
MONGO_USERNAME=gs1resolver
```

## Applying Configuration Changes

After modifying `.env`, restart the services:

```bash
# Restart all services
docker-compose restart

# Or restart a specific service
docker-compose restart data-entry-service

# Or recreate containers (if environment variables changed)
docker-compose up -d --force-recreate
```

## Security Best Practices

### 1. Protect the .env File

Add `.env` to your `.gitignore`:
```bash
echo ".env" >> .gitignore
```

### 2. Use Strong Credentials

- **JWT_SECRET_KEY:** At least 32 characters, random, cryptographically secure
- **DEFAULT_USER_PASSWORD:** At least 12 characters, mix of letters, numbers, symbols
- **Database Passwords:** Strong, unique passwords

### 3. Different Credentials per Environment

Use different `.env` files for development, staging, and production:
- `.env.development`
- `.env.staging`
- `.env.production`

Then specify the file when running docker-compose:
```bash
docker-compose --env-file .env.production up -d
```

### 4. Rotate Credentials Regularly

Change passwords and JWT secret keys periodically:
1. Generate new credentials
2. Update `.env` file
3. Restart services
4. Inform users to re-authenticate (JWT tokens will be invalidated)

**Important:** Changing `JWT_SECRET_KEY` invalidates all existing tokens!

### 5. Use Secrets Management (Production)

For production deployments, consider using:
- **Docker Secrets** (Docker Swarm)
- **Kubernetes Secrets**
- **HashiCorp Vault**
- **AWS Secrets Manager**
- **Azure Key Vault**
- **Google Secret Manager**

### 6. HTTPS in Production

Always use HTTPS in production to protect:
- JWT tokens in transit
- User credentials
- API data

## Troubleshooting

### Changes not taking effect

1. **Verify the .env file is in the correct location:**
   ```bash
   ls -la .env
   ```
   Should be in the same directory as `docker-compose.yml`

2. **Check the file format:**
   - No spaces around `=`
   - No quotes around values (unless the value contains spaces)
   - One variable per line

3. **Restart the services:**
   ```bash
   docker-compose down
   docker-compose up -d
   ```

### JWT Authentication not working

1. **Check the environment variables in the container:**
   ```bash
   docker exec data-entry-server env | grep JWT
   ```

2. **Verify the values match your .env file:**
   ```bash
   cat .env | grep JWT
   ```

3. **Check if JWT_SECRET_KEY is set:**
   ```bash
   docker exec data-entry-server env | grep JWT_SECRET_KEY
   ```

4. **Check the logs for authentication errors:**
   ```bash
   docker logs data-entry-server | grep -i "auth\|token\|jwt"
   ```

### Token expired errors

If you see "Token has expired" errors:
1. The token is older than `JWT_EXPIRATION_HOURS`
2. Obtain a new token by calling `POST /api/auth` again

### Database connection issues

**PostgreSQL (Data Entry Service):**
```bash
# Check if PostgreSQL is running
docker-compose ps postgres-service

# Check PostgreSQL logs
docker logs postgres-server

# Test connection
docker exec postgres-server pg_isready -U gs1resolver -d resolver_ce
```

**MongoDB (Web Service):**
```bash
# Check if MongoDB is running
docker-compose ps database-service

# Check MongoDB logs
docker logs database-server
```

### Permission denied

The .env file should be readable:
```bash
chmod 600 .env
```

## Testing Configuration

### Test JWT Authentication

```bash
# Get values from .env
source .env

# Test authentication - Get JWT token
curl -X POST http://localhost:8080/api/auth \
  -H "Content-Type: application/json" \
  -d "{
    \"username\": \"$DEFAULT_USER_ID\",
    \"password\": \"$DEFAULT_USER_PASSWORD\"
  }"

# Expected response:
# {
#   "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
#   "token_type": "Bearer",
#   "expires_in": 86400,
#   "expires_at": "2025-12-21T16:30:00Z"
# }
```

### Test with JWT Token

```bash
# Save the token
TOKEN="<paste-your-jwt-token-here>"

# Test a protected endpoint
curl -X POST http://localhost:8080/api/new \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '[{
    "anchor": "/01/12345678901234",
    "itemDescription": "Test Product",
    "defaultLinktype": "gs1:pip",
    "links": [{
      "linktype": "gs1:pip",
      "href": "https://example.com",
      "title": "Product Info",
      "type": "text/html",
      "hreflang": ["en"]
    }]
  }]'
```

## Advanced Configuration

### Using Environment-Specific Files

1. **Create environment-specific files:**
   ```bash
   # Development (still use secure random values)
   cat > .env.dev << EOF
   JWT_SECRET_KEY=$(openssl rand -base64 32)
   JWT_EXPIRATION_HOURS=168
   DEFAULT_USER_ID=admin
   DEFAULT_USER_PASSWORD=$(openssl rand -base64 16)
   POSTGRES_PASSWORD=$(openssl rand -base64 32)
   MONGO_PASSWORD=$(openssl rand -base64 32)
   EOF

   # Production (shorter token expiration)
   cat > .env.prod << EOF
   JWT_SECRET_KEY=$(openssl rand -base64 32)
   JWT_EXPIRATION_HOURS=1
   DEFAULT_USER_ID=admin
   DEFAULT_USER_PASSWORD=$(openssl rand -base64 16)
   POSTGRES_PASSWORD=$(openssl rand -base64 32)
   MONGO_PASSWORD=$(openssl rand -base64 32)
   EOF
   ```

2. **Use with docker-compose:**
   ```bash
   # Development
   docker-compose --env-file .env.dev up -d

   # Production
   docker-compose --env-file .env.prod up -d
   ```

### Environment Variable Priority

Docker Compose uses this priority (highest to lowest):
1. Variables set in the shell
2. Variables from `.env` file
3. Default values in `docker-compose.yml`

Example:
```bash
# Override .env with shell variable
JWT_SECRET_KEY=temporary-key docker-compose up -d
```

## Migration from SESSION_TOKEN

If you're upgrading from the old SESSION_TOKEN system:

1. **Update .env file:**
   ```bash
   # Remove (old)
   # SESSION_TOKEN=secret

   # Add (new)
   JWT_SECRET_KEY=$(openssl rand -base64 32)
   JWT_EXPIRATION_HOURS=24
   ```

2. **Rebuild and restart:**
   ```bash
   docker-compose down
   docker-compose build data-entry-service
   docker-compose up -d
   ```

3. **Update clients:**
   - Implement token refresh logic (tokens now expire)
   - Handle 403 errors (token expired)
   - Re-authenticate when needed

## Support

For more information:
- [JWT Authentication Guide](data_entry_server/JWT_AUTHENTICATION.md)
- [Docker Compose Environment Variables](https://docs.docker.com/compose/environment-variables/)
- [Main README](README.md)
