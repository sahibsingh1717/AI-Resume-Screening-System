# Job API Integration

This folder contains normalized adapters for live job providers.

## IndianAPI

`providers/indianapi.py` connects to the IndianAPI Jobs API:

- Base: `https://jobs.indianapi.in`
- Endpoint: `GET /jobs`
- Auth header: `x-api-key`
- Location filter: `location`
- Title/keyword filter: `title`
- Limit: `limit`

Configure the key in `.env` using `INDIANAPI_API_KEY`.

Official docs: https://indianapi.in/documentation/jobs-api
