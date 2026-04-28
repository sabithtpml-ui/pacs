# PACS Development and Deployment Setup Guide

## Local Development
1. Clone the repository
2. Copy `.env.example` to `.env` and fill in secrets
3. Run `docker compose up -d`
4. Access `http://localhost/` for the web app

## Production
1. Provision VMs and domains
2. Populate `/run/secrets/` as per `docker-compose.prod.yml` requirements
3. Start the stack: `docker-compose -f docker-compose.prod.yml up -d`
