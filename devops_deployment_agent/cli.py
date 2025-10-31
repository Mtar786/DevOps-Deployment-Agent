"""Command line interface for the DevOps Deployment Agent.

This module defines a small CLI with three sub‑commands:

* ``init`` – bootstrap a new project directory and Git repository.
* ``setup`` – generate a GitHub Actions workflow for CI/CD.
* ``deploy`` – trigger a deployment on the chosen provider.

Each sub‑command delegates to helper functions defined below.  The CLI
uses ``argparse`` to parse command line arguments.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Optional

from . import render_client, vercel_client, utils


def init_project(name: str, path: str = ".") -> None:
    """Create a new project directory with a README and Git repository.

    Args:
        name: Name of the project (and directory to create).
        path: Parent directory under which the new project directory
            should be created.  Defaults to the current working directory.
    """
    project_path = Path(path) / name
    if project_path.exists():
        print(f"Error: {project_path} already exists", file=sys.stderr)
        sys.exit(1)
    utils.ensure_dir(project_path)
    # Create a starter README
    readme_path = project_path / "README.md"
    utils.write_file(readme_path, f"# {name}\n\nThis project was bootstrapped by DevOps Deployment Agent.\n")
    # Initialize a git repository and commit
    try:
        utils.run_command(["git", "init"], cwd=str(project_path))
        utils.run_command(["git", "add", "README.md"], cwd=str(project_path))
        utils.run_command(["git", "commit", "-m", "Initial commit"], cwd=str(project_path))
        print(f"Initialized empty Git repository in {project_path}")
    except Exception as e:
        print(f"Warning: failed to run git commands: {e}")


def setup_workflow(
    provider: str,
    directory: str = ".",
    branch: str = "main",
    service_id: Optional[str] = None,
    name: Optional[str] = None,
) -> None:
    """Generate a GitHub Actions workflow for the selected provider.

    Args:
        provider: Either ``"render"`` or ``"vercel"``.
        directory: Project root where the workflow file should be created.
        branch: Git branch on which to trigger the workflow.  Defaults to ``main``.
        service_id: For Render deployments, the service ID (required for Render).
        name: For Vercel deployments, the project name or ID (required for Vercel).
    """
    workflow_dir = Path(directory) / ".github" / "workflows"
    utils.ensure_dir(workflow_dir)
    workflow_path = workflow_dir / "deploy.yml"
    if provider == "render":
        if not service_id:
            print("Error: --service-id is required for Render provider", file=sys.stderr)
            sys.exit(1)
        deploy_cmd = (
            "python -m devops_deployment_agent.cli deploy "
            "--provider render "
            f"--service-id ${{ secrets.RENDER_SERVICE_ID }} "
            f"--token ${{ secrets.RENDER_API_KEY }}"
        )
    else:  # vercel
        if not name:
            print("Error: --name is required for Vercel provider", file=sys.stderr)
            sys.exit(1)
        deploy_cmd = (
            "python -m devops_deployment_agent.cli deploy "
            "--provider vercel "
            f"--name ${{ secrets.VERCEL_PROJECT_NAME }} "
            f"--token ${{ secrets.VERCEL_TOKEN }}"
        )
    workflow_content = f"""name: Deploy\n"""
    workflow_content += "on:\n  push:\n    branches:\n      - {branch}\n\n".format(branch=branch)
    workflow_content += "jobs:\n  deploy:\n    runs-on: ubuntu-latest\n    steps:\n      - uses: actions/checkout@v3\n      - name: Set up Python\n        uses: actions/setup-python@v4\n        with:\n          python-version: '3.x'\n      - name: Install dependencies\n        run: pip install requests\n      - name: Trigger deploy\n        run: |\n          {deploy_cmd}\n".format(deploy_cmd=deploy_cmd)
    utils.write_file(workflow_path, workflow_content)
    print(f"Generated GitHub Actions workflow at {workflow_path}")


def deploy(
    provider: str,
    token: str,
    service_id: Optional[str] = None,
    name: Optional[str] = None,
    commit_id: Optional[str] = None,
    message: Optional[str] = None,
    directory: Optional[str] = None,
) -> None:
    """Dispatch a deployment to the selected provider.

    Args:
        provider: Either ``"render"`` or ``"vercel"``.
        token: API token for the provider.
        service_id: Required for Render deployments.
        name: Project name or ID for Vercel deployments.
        commit_id: Optional commit SHA for Render deploys.
        message: Optional deploy message for Render.
        directory: Directory to package and upload for Vercel.
    """
    if provider == "render":
        if not service_id:
            print("Error: --service-id is required for Render provider", file=sys.stderr)
            sys.exit(1)
        result = render_client.trigger_deploy(
            service_id=service_id,
            api_key=token,
            commit_id=commit_id,
            message=message,
        )
    else:
        if not name:
            print("Error: --name is required for Vercel provider", file=sys.stderr)
            sys.exit(1)
        result = vercel_client.create_deployment(
            token=token,
            name=name,
            directory=directory,
        )
    print(json.dumps(result, indent=2))


def main(argv: Optional[list[str]] = None) -> None:
    parser = argparse.ArgumentParser(
        description="DevOps Deployment Agent: bootstrap projects and deploy to Render or Vercel"
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    # init subcommand
    init_parser = subparsers.add_parser("init", help="initialize a new project directory and Git repo")
    init_parser.add_argument("name", help="Name of the project/directory to create")
    init_parser.add_argument("--path", default=".", help="Parent directory to create the project in")
    # setup subcommand
    setup_parser = subparsers.add_parser("setup", help="generate a CI/CD workflow for GitHub Actions")
    setup_parser.add_argument("--provider", choices=["render", "vercel"], required=True, help="Deployment provider")
    setup_parser.add_argument("--directory", default=".", help="Project root (default: current directory)")
    setup_parser.add_argument("--branch", default="main", help="Branch to trigger on (default: main)")
    setup_parser.add_argument("--service-id", help="Render service ID (for Render provider)")
    setup_parser.add_argument("--name", help="Project name or ID (for Vercel provider)")
    # deploy subcommand
    deploy_parser = subparsers.add_parser("deploy", help="trigger a deployment on the chosen provider")
    deploy_parser.add_argument("--provider", choices=["render", "vercel"], required=True, help="Deployment provider")
    deploy_parser.add_argument("--token", required=True, help="API token (Render API key or Vercel token)")
    deploy_parser.add_argument("--service-id", help="Render service ID (required for Render)")
    deploy_parser.add_argument("--name", help="Project name or ID (required for Vercel)")
    deploy_parser.add_argument("--commit-id", help="Commit SHA to deploy (Render only)")
    deploy_parser.add_argument("--message", help="Deployment message (Render only)")
    deploy_parser.add_argument(
        "--directory",
        help="Directory to package for Vercel deployments (optional). If omitted, Vercel builds from connected repo.",
    )

    args = parser.parse_args(argv)
    if args.command == "init":
        init_project(args.name, path=args.path)
    elif args.command == "setup":
        setup_workflow(
            provider=args.provider,
            directory=args.directory,
            branch=args.branch,
            service_id=args.service_id,
            name=args.name,
        )
    elif args.command == "deploy":
        deploy(
            provider=args.provider,
            token=args.token,
            service_id=args.service_id,
            name=args.name,
            commit_id=args.commit_id,
            message=args.message,
            directory=args.directory,
        )
    else:
        parser.print_help()


if __name__ == "__main__":  # pragma: no cover
    main()