#!/bin/bash
# Register GTIN + Serial Number with template variables (dynamic support)
# Usage: ./register_gtin_with_template.sh
# This registration supports any serial number (e.g., /01/09506000134376/21/XYZ999)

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
        "itemDescription": "Product with serial number (dynamic)",
        "defaultLinktype": "gs1:pip",
        "qualifiers": [
            {
                "21": "{serialnumber}"
            }
        ],
        "links": [
            {
                "linktype": "gs1:pip",
                "href": "https://gs1japan.hatenablog.com/serial/{serialnumber}",
                "title": "Detailed information for serialized product",
                "type": "text/html",
                "hreflang": [
                    "en"
                ]
            },
            {
                "linktype": "gs1:certificationInfo",
                "href": "https://example.com/cert/{serialnumber}",
                "title": "Certification information (Serial: {serialnumber})",
                "type": "application/pdf",
                "hreflang": [
                    "en"
                ]
            }
        ]
    }
]'
