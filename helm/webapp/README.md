# WebApp Helm Chart (`h9jywahw`)

This Helm chart deploys the two-tier web application (Nginx frontend, Python Flask backend, HPA, and Python load generator).

## Usage

```bash
helm lint ./helm/webapp
helm upgrade --install webapp ./helm/webapp --namespace h9jywa --create-namespace
helm uninstall webapp -n h9jywa