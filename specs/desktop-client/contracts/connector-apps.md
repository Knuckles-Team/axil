# Seam: the app of a connector at every front door

Provider: arbora ARBORA-FLEET-R173
Consumer: axil AXIL-CLIENT-R063
Provider: arbora ARBORA-FLEET-R173.1
Consumer: axil AXIL-CLIENT-R063
Provider: arbora ARBORA-FLEET-R173.2
Consumer: axil AXIL-CLIENT-R063
Provider: arbora ARBORA-FLEET-R173.3
Consumer: axil AXIL-CLIENT-R063.1
Provider: arbora ARBORA-ACCEPTANCE-R007.13
Consumer: axil AXIL-CLIENT-R063.1
Provider: arbora-city CITY-PACKAGE-R018
Consumer: axil AXIL-CLIENT-R063.1

## Wire shape

The connector carries the description of its app in its pack: a version, a digest, the things with their fields, lists and relations, and the actions with their form and what each does. Arbora gives it with `fleet.apps.get`, cut to what the person may use, together with the account that the calls use. An action goes through `fleet.call`. What is open stands in one view with a revision, which `fleet.apps.view.get` and `fleet.apps.view.put` read and write. An address of arbora names one thing and holds no right, no secret and no content; `doors.open` tells what it is and which front doors show it.

## Refusal codes

`NOT_FOUND` for an app or a thing that does not exist or that the person may not see. `FORBIDDEN` for an action without the right. `CONFIRMATION_REQUIRED` and `INTERACTION_REQUIRED` ask the person. `REVISION_CONFLICT` says that the view changed meanwhile. `UNAVAILABLE` names a connector that does not answer.

## Authoritative types

The pack of the connector is authoritative for the description. Arbora is authoritative for what a person may do, for the view and for the addresses. The system behind the connector is authoritative for its records and for the rights of the account. A front end holds none of these.

## Test vectors

`tests/fleet/test_connector_apps_served.py` of arbora (planned) holds two people with different rights and three connectors, one each for a web interface, a query language and MCP tools.
