#!/bin/bash
# Register GTIN-only + Serial Number entries
# Usage: ./register_gtin_with_serial.sh

curl --location 'http://localhost:8080/api/new' \
--header 'Content-Type: application/json' \
--header 'Authorization: Bearer secret' \
--data '[
    {
        "anchor": "/01/09506000134376",
        "itemDescription": "Product name or description (GTIN-only)",
        "defaultLinktype": "gs1:pip",
        "links": [
            {
                "linktype": "gs1:pip",
                "href": "https://gs1japan.hatenablog.com/",
                "title": "Product information page",
                "type": "text/html",
                "hreflang": [
                    "en"
                ]
            }
        ]
    },
    {
        "anchor": "/01/09506000134376",
        "itemDescription": "Product with serial number",
        "defaultLinktype": "gs1:pip",
        "qualifiers": [
            {
                "21": "ABC123"
            }
        ],
        "links": [
            {
                "linktype": "gs1:pip",
                "href": "https://gs1japan.hatenablog.com/entry/serial-abc123",
                "title": "Detailed information for serialized product",
                "type": "text/html",
                "hreflang": [
                    "en"
                ]
            },
            {
                "linktype": "gs1:certificationInfo",
                "href": "https://example.com/cert/ABC123",
                "title": "Certification information",
                "type": "application/pdf",
                "hreflang": [
                    "en"
                ]
            }
        ]
    }
]'
