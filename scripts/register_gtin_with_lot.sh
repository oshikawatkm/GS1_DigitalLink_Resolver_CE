#!/bin/bash
# Register GTIN-only + Lot Number entries
# Usage: ./register_gtin_with_lot.sh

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
        "itemDescription": "Product with lot number",
        "defaultLinktype": "gs1:pip",
        "qualifiers": [
            {
                "10": "LOT123"
            }
        ],
        "links": [
            {
                "linktype": "gs1:pip",
                "href": "https://gs1japan.hatenablog.com/entry/lot-123",
                "title": "Detailed information for lot-numbered product",
                "type": "text/html",
                "hreflang": [
                    "en"
                ]
            },
            {
                "linktype": "gs1:certificationInfo",
                "href": "https://example.com/cert/LOT123",
                "title": "Lot certification information",
                "type": "application/pdf",
                "hreflang": [
                    "en"
                ]
            }
        ]
    }
]'
