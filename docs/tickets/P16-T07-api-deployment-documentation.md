# P16-T07 - API and Deployment Documentation

## Delivered

| Document | Content |
|---|---|
| [Running it](../running.md) | First start, profiles, addresses, backup, problems |
| [API of the shop](../api/shopsphere-api.md) | All endpoints with their access |
| [API of AMS](../api/ams-api.md) | The same. Before, whole groups were missing |

The API of AMS can also be tried out at `/docs`. FastAPI creates that page from the code.

## Documents that cannot forget anything

Written lists become outdated. So two tests ask the running application for its endpoints and look for each one in the document:

- `ApiSecurityTest.theDocumentationNamesEveryEndpoint`
- `ai/ams-api/tests/test_api_documentation.py`

At their first run they found 2 endpoints of the shop and 16 of AMS that nobody had written down.

One of them, `GET /admin/test`, was left over from Phase 1 and did nothing. It was removed.

## Also checked

- The command that fills in the missing secrets, together with each combination of profiles: Compose accepts all of them.
- The backup: the [resilience test](P15-T04-resilience-testing.md) now makes a copy of the shop with `pg_dump`, restores it into a new database and compares orders, payments and stock.

## Alternatives

| Alternative | Why not |
|---|---|
| Swagger for the shop, too (springdoc) | One more library for a page that two people read. For an API with customers from outside, it would be right |
| A website for the documents (Docusaurus, MkDocs) | GitHub shows Markdown and Mermaid already |

## Known limits

- The tests find a missing endpoint, but not a wrong description.
- Deployment on AWS is [described](P14-T09-deployment-pipeline.md), but nobody has done it.
