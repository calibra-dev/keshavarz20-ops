# Keshavarz20 GitHub Local Bridge V3

## Why this exists

The Windows self-hosted GitHub Actions runner can reach `api.github.com`, but the current network path times out or fails TLS to GitHub Actions Results endpoints such as `results-receiver.actions.githubusercontent.com` and Azure Blob storage. That prevents reliable job finalization even when the local runner itself is healthy.

Bridge V3 therefore does **not** use GitHub Actions at all. It uses only:

1. ChatGPT/GitHub writes a JSON request to `bridge-v3-queue/`.
2. A local PowerShell agent on the Windows PC polls the GitHub Contents API (`api.github.com`).
3. The agent calls `https://keshavarz20.com/wp-json/keshavarz20-ops/v2/execute` using a dedicated WordPress Application Password.
4. The agent writes a JSON result to `bridge-v3-results/` through the GitHub Contents API.
5. ChatGPT reads the result from GitHub.

This avoids GitHub-hosted runner billing and avoids GitHub Actions Results/Azure endpoints entirely.

## Security model

- Use a fine-grained GitHub token restricted to repository `calibra-dev/keshavarz20-ops` with **Contents: Read and write** only.
- Use a dedicated WordPress Application Password for this bridge.
- Never paste either secret into ChatGPT.
- Installer stores both secrets with Windows DPAPI using `ConvertFrom-SecureString`, bound to the Windows user that runs the agent.
- Do not upload `%ProgramData%\Keshavarz20Bridge\config.json`.

## Install

Place these two files in the same folder on Windows:

- `tools/install-k20-local-bridge.ps1`
- `tools/k20-github-local-bridge-agent.ps1`

Open **PowerShell as Administrator** in that folder and run:

```powershell
Set-ExecutionPolicy -Scope Process Bypass -Force
.\install-k20-local-bridge.ps1
```

The installer prompts locally for:

- WordPress username
- GitHub fine-grained token
- WordPress Application Password

It installs an at-logon Scheduled Task named:

`Keshavarz20 GitHub Local Bridge V3`

The agent polls every 20 seconds by default.

## Queue format

Example read-only request:

```json
{"mode":"inspect","resource":"post","id":140008,"changes":{}}
```

Place it in:

`bridge-v3-queue/<unique-name>.json`

The result is written to:

`bridge-v3-results/<same-name>.json`

## Acceptance test

1. Agent task is Running.
2. `api.github.com` is reachable.
3. A read-only request is committed to `bridge-v3-queue/`.
4. A matching result appears in `bridge-v3-results/`.
5. `http_code` is 2xx.
6. Response data corresponds to the requested WordPress object.
7. Only after read-only acceptance should controlled writes be tested.

## Rollback

```powershell
Stop-ScheduledTask -TaskName 'Keshavarz20 GitHub Local Bridge V3' -ErrorAction SilentlyContinue
Unregister-ScheduledTask -TaskName 'Keshavarz20 GitHub Local Bridge V3' -Confirm:$false -ErrorAction SilentlyContinue
Remove-Item "$env:ProgramData\Keshavarz20Bridge" -Recurse -Force
```

Revoke the dedicated GitHub fine-grained token and the dedicated WordPress Application Password after removal.
