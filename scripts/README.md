# Data Registration Scripts

This directory contains curl scripts for registering data to the GS1 Digital Link Resolver.

## Prerequisites

- Resolver server is running at `http://localhost:8080`
- Authentication token is configured (default: `secret`)

## Script List

### 1. register_gtin_only.sh
Script to register GTIN-only entry

```bash
./scripts/register_gtin_only.sh
```

**Registration content:**
- GTIN: 01/09506000134376
- Qualifiers: none
- Links: Product information page, list of retailers

**Testing:**
```bash
curl http://localhost:8080/01/09506000134376
curl "http://localhost:8080/01/09506000134376?linkType=linkset"
```

---

### 2. register_gtin_with_serial.sh
Script to register GTIN-only + Serial Number entries

```bash
./scripts/register_gtin_with_serial.sh
```

**Registration content:**
- GTIN-only: 01/09506000134376 (no qualifiers)
- With serial number: 01/09506000134376/21/ABC123
- Links: Product information, certification information

**Testing:**
```bash
# GTIN-only
curl http://localhost:8080/01/09506000134376

# With serial number
curl http://localhost:8080/01/09506000134376/21/ABC123

# Linkset (includes both GTIN-only and serial-numbered entries)
curl "http://localhost:8080/01/09506000134376/21/ABC123?linkType=linkset"
```

---

### 3. register_gtin_with_lot.sh
Script to register GTIN-only + Lot Number entries

```bash
./scripts/register_gtin_with_lot.sh
```

**Registration content:**
- GTIN-only: 01/09506000134376 (no qualifiers)
- With lot number: 01/09506000134376/10/LOT123
- Links: Product information, lot certification information

**Testing:**
```bash
# GTIN-only
curl http://localhost:8080/01/09506000134376

# With lot number
curl http://localhost:8080/01/09506000134376/10/LOT123

# Linkset (includes both GTIN-only and lot-numbered entries)
curl "http://localhost:8080/01/09506000134376/10/LOT123?linkType=linkset"
```

---

### 4. register_gtin_with_template.sh
Script to register GTIN + Serial Number with template variables for dynamic support

```bash
./scripts/register_gtin_with_template.sh
```

**Registration content:**
- GTIN-only: 01/09506000134376 (no qualifiers)
- With serial number (template variable): 01/09506000134376/21/{serialnumber}
- URLs in links contain `{serialnumber}` which is replaced at request time

**Testing:**
```bash
# Can access with any serial number
curl http://localhost:8080/01/09506000134376/21/XYZ999
curl http://localhost:8080/01/09506000134376/21/12345
curl http://localhost:8080/01/09506000134376/21/TEST-001

# Linkset
curl "http://localhost:8080/01/09506000134376/21/XYZ999?linkType=linkset"
```

## Customization

You can edit each script to customize:

- `anchor`: GTIN (e.g., `/01/09506000134376`)
- `itemDescription`: Product description
- `defaultLinktype`: Default link type
- `qualifiers`: AI element codes (10: lot number, 21: serial number, etc.)
- `links`: Link information (href, title, type, hreflang, etc.)

## Notes

- If data for the specified GTIN already exists before running the script, it may be overwritten
- Using template variables (e.g., `{serialnumber}`, `{lotnumber}`) allows dynamic support for any serial/lot number without pre-registering individual values
- Modify the authentication token (`Authorization: Bearer secret`) according to your environment
