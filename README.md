# DevOps Deployment Agent

DevOps Deployment Agent is a command‑line tool that helps you bootstrap a new project
repository, set up continuous integration and continuous deployment (CI/CD), and
perform programmatic deployments to popular hosting providers such as
[Render](https://render.com) and [Vercel](https://vercel.com).  The goal of this
tool is to reduce the friction of creating a new service by automating the
initial scaffolding and deployment steps.

## Features

* **Project bootstrapping** – initialize a new Git repository with a
  sensible directory layout and a starter `README.md`.
* **CI/CD configuration** – generate a GitHub Actions workflow that builds
  and deploys your application on every push to the main branch.  The
  workflow uses the appropriate provider API and reads credentials from
  environment variables or GitHub secrets.
* **Deployment commands** – invoke the Render and Vercel REST APIs to
  trigger a deployment of your service.  The API requests are sent over
  HTTPS and authenticate via bearer tokens.

## Architecture

The project is implemented in Python and uses the built‑in
[`argparse`](https://docs.python.org/3/library/argparse.html) module to parse
CLI arguments.  It is divided into a few modules:

| Module               | Responsibility                                                   |
|----------------------|------------------------------------------------------------------|
| `cli.py`            | The command‑line interface.  Parses arguments and dispatches to   |
|                      | sub‑commands such as `init` (create a repo), `setup` (generate    |
|                      | a CI workflow) and `deploy` (call the provider API).              |
| `render_client.py`   | Contains a thin wrapper around the Render REST API.  It knows     |
|                      | how to trigger a deploy by sending a `POST` request to            |
|                      | `https://api.render.com/v1/services/{service_id}/deploys`.  The    |
|                      | Render API expects the `Authorization` header with a bearer token |
|                      | and uses JSON to encode requests【296742418727465†L206-L241】.      |
| `vercel_client.py`   | Contains a wrapper for the Vercel REST API.  It issues a `POST`    |
|                      | request to create a new deployment at the `/v13/deployments`       |
|                      | endpoint.  According to the Vercel API basics, all endpoints live |
|                      | under `https://api.vercel.com`, require JSON encoded bodies and    |
|                      | the `Authorization: Bearer <TOKEN>` header【532354904781907†L76-L113】. |
| `utils.py`           | Miscellaneous helpers such as running shell commands (e.g.,       |
|                      | `git init`) and writing files to disk.                            |

Note that this package deliberately does not expose your tokens or secrets in
the repository.  All API keys must be supplied via environment variables or
securely stored in GitHub Secrets.  Never commit your Render or Vercel
credentials to source control.

## Getting started

### Prerequisites

* **Python 3.8 or later** – This project uses modern Python features such as
  type annotations.
* **Git** – The `init` subcommand runs `git init` to create a new repository.
* **curl** or network connectivity – The deployment commands use Python’s
  [`requests`](https://pypi.org/project/requests/) library to make HTTPS calls.

If you intend to run deployments from GitHub Actions then you will also
need a GitHub repository and appropriate secrets.  See the CI/CD section
below for details.

### Installation

Clone this repository and install the package in editable mode:

```bash
git clone <your-fork-url> devops-deployment-agent
cd devops-deployment-agent
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

> **Note:** For convenience the library’s only dependency is the
> [`requests`](https://pypi.org/project/requests/) library.  If you do not
> already have it installed it will be pulled in automatically by `pip`.

### Usage

You can invoke the CLI via the `python -m` syntax or by installing the
package and using the `devops-deployment-agent` entry point.  The basic
sub‑commands are:

#### Initialize a new repository

```bash
python -m devops_deployment_agent.cli init myservice
```

This creates a directory called `myservice` containing a starter
README, initializes a Git repository, and makes the first commit.  You
can optionally specify `--path` to put the project in a different
location.

#### Generate a GitHub Actions workflow

```bash
python -m devops_deployment_agent.cli setup \
    --provider render \
    --service-id srv-xxxxxxxx \
    --branch main
```

This writes a workflow YAML file to `.github/workflows/deploy.yml` in
your project.  The workflow is configured to run on pushes to the
specified branch and calls the appropriate deploy function.  For Render
deployments you must provide your service ID (which starts with
`srv-`) and ensure the `RENDER_API_KEY` is available as a GitHub
secret.  For Vercel deployments you would pass `--provider vercel` and
provide a project name or ID along with a `VERCEL_TOKEN` secret.

#### Trigger a deployment

```bash
python -m devops_deployment_agent.cli deploy \
    --provider render \
    --service-id srv-xxxxxxxx \
    --token $RENDER_API_KEY
```

This command calls the Render REST API to create a new deploy for the
given service ID.  The API requires an authorization header in the form
`Authorization: Bearer <YOUR_API_KEY>`【296742418727465†L206-L241】.  Similarly, to
deploy to Vercel you would invoke

```bash
python -m devops_deployment_agent.cli deploy \
    --provider vercel \
    --token $VERCEL_TOKEN \
    --name myservice
```

The Vercel API also uses bearer token authentication and JSON
requests【532354904781907†L76-L113】.  If your project lives within a Team you may
need to append a `teamId` query parameter to the API endpoints to
target the correct scope【532354904781907†L144-L156】.  See the official
documentation for full details.

### CI/CD with GitHub Actions

When you run the `setup` subcommand the tool will generate a workflow file
similar to the following:

```yaml
name: Deploy
on:
  push:
    branches: [ "main" ]

jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
    - uses: actions/checkout@v3
    - name: Set up Python
      uses: actions/setup-python@v4
      with:
        python-version: '3.x'
    - name: Install dependencies
      run: pip install requests
    - name: Trigger deploy
      run: |
        python -m devops_deployment_agent.cli deploy \
          --provider ${PROVIDER} \
          --service-id ${{ secrets.RENDER_SERVICE_ID }} \
          --token ${{ secrets.RENDER_API_KEY }}
      env:
        PROVIDER: render
```

For Vercel, replace `RENDER_SERVICE_ID` and `RENDER_API_KEY` with
`VERCEL_TOKEN` and optionally `PROJECT_NAME` or `PROJECT_ID` depending
on your deployment strategy.  You should store these values as GitHub
Secrets so that they are available to the workflow at runtime.  GitHub
Secrets are encrypted environment variables and are never exposed in the
repository.

### Security considerations

* **Never commit secrets to version control.**  Both Render and Vercel
  require API keys for authentication; treat them as confidential.
* **Use service IDs instead of names** when possible.  Service IDs are
  globally unique and reduce ambiguity.
* **Review API responses before acting on them.**  The tool prints the
  JSON returned by the providers so that you can understand what
  happened.

### Limitations

This tool provides only a minimal wrapper around the Render and Vercel
APIs.  It does not currently support creating services or projects
programmatically.  To create a new Render service or Vercel project you
should first set those up manually through the dashboards.  Once you
have a service or project in place, DevOps Deployment Agent can
automate subsequent deploys and CI/CD configuration.

## References

* Render API overview: the Render REST API lets you manage services,
  deploys and other resources using HTTP requests.  To authenticate
  requests you create an API key in the Render Dashboard and send it
  in the `Authorization` header【296742418727465†L206-L241】.
* Vercel REST API basics: Vercel’s API endpoints live under
  `https://api.vercel.com`, expect JSON request bodies, and require a
  bearer token for authentication【532354904781907†L76-L113】.
