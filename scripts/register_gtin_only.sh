#!/bin/bash
# Register GTIN-only entry
# Usage: ./register_gtin_only.sh

curl --location 'http://localhost:8080/api/new' \
--header 'Content-Type: application/json' \
--header 'Authorization: Bearer secret' \
--data '[
    {
        "anchor": "/01/09506000134376",
        "itemDescription": "Product name or description",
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
            },
            {
                "linktype": "gs1:hasRetailers",
                "href": "https://example.com/retailers",
                "title": "List of retailers",
                "type": "text/html",
                "hreflang": [
                    "en"
                ]
            }
        ]
    }
]'
