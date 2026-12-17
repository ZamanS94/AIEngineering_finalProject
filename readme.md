# Agentic AI-RAN Project: Natural-Language Intent to Network Configuration

A multi-agent system that turns an operator's request in plain language (for example "Minimize power overnight on cell-001") into a validated RAN configuration. The agents are built with Google ADK and talk to each other over A2A. They read data and save decisions through an MCP server. The output is one JSON file per agent and intent. Nothing is applied to a live network.

## Architecture

```text
root_agent (SequentialAgent)
 |- intake_agent                 checks the request, creates the structured intent
 |- review loop (max 3 rounds)   rag_classifier (web search) + critic_agent
 |- dispatcher_agent             sends the intent over A2A to one manager
        |- L1 manager (port 8101)
        |    |- physical_agent (8111)
        |    '- cloud_agent (8112)
        '- L2 manager (port 8102)
             |- power_agent (8113)
             '- resource_agent (8114)

MCP server (port 8080): new_intent_id, web_search, kpi_query, history_read, write_decision
```

Each worker reads KPIs and history through MCP. It asks its same-layer peer once over A2A (physical with cloud, power with resource) and adjusts its draft if the peer reports a problem. It then writes its own decision. If the peer is unreachable, the worker writes nothing. `write_decision` checks every decision against fixed limits before saving it.

## Requirements

- Windows with PowerShell, or macOS, with Python 3.11
- Internet access (model API and web search)
- Free ports: 8080, 8101, 8102, 8111, 8112, 8113, 8114
- A model API key, set as `LEHMUS_API_KEY` in an external `.env` file. This is a University of Oulu Lehmus key. Other users need their own key, or must change the model in `root_agent/llm.py`.

## Step-by-step: how to run

Use the same PowerShell window (Windows) or Terminal window (macOS) for steps 2 to 6.

1. Get the project and open PowerShell (Windows) or Terminal (macOS) in its folder.

```bash
git clone https://github.com/ZamanS94/AIEngineering_finalProject.git
cd AIEngineering_finalProject
```

2. Create and activate one virtual environment.

On Windows:

```powershell
python -m venv C:\venvs\ran-agents
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
C:\venvs\ran-agents\Scripts\Activate.ps1
```

On macOS:

```bash
python3.11 -m venv .venv
source .venv/bin/activate
```

3. Install the pinned dependencies (google-adk 1.39.1, a2a-sdk 0.3.26, fastmcp 3.4.11, litellm 1.105.7, python-dotenv 1.1.0, ddgs 9.16.1).

```bash
python -m pip install -r requirements.txt
```

4. Create a file named `.env` in the parent directory of the project root, outside the project folder. For example, if the project is located at `C:\agenticAI\finalProject`, create the `.env` file at `C:\agenticAI\.env`. Add the model API key:

```env
LEHMUS_API_KEY=your_key_here
```

The application loads the API key from this external file. Do not place `.env` inside the project folder or commit it to GitHub.

5. Start all seven servers (MCP server, four workers, two managers).

On Windows:

```powershell
powershell -ExecutionPolicy Bypass -File .\start_all.ps1
```

On macOS:

```bash
chmod +x start_all.sh stop_all.sh
./start_all.sh
```

Wait until ports 8080, 8101, 8102 and 8111 to 8114 all show `UP`.

6. Start the root pipeline and type a request.

```bash
adk run root_agent
```

7. Try the given intents from the Test intents table. Each request takes about 2 to 3 minutes. The final result is shown in the CLI on the `[dispatcher_agent]:` line. After a successful task, the decisions are written to `mcp_server/data/decisions`, one file per worker involved.

8. Stop all servers when you are done.

On Windows:

```powershell
powershell -ExecutionPolicy Bypass -File .\stop_all.ps1
```

On macOS:

```bash
./stop_all.sh
```

Restart all servers after any code or prompt change, because every agent runs as its own process.

## Data

Everything the agents need is in the `data` folder of the `mcp_server` folder. Do not delete it.

| Folder | Contents | Access |
| --- | --- | --- |
| `mcp_server/data/kpi/` | `l1_state.json`, `l1_phy_timeseries.csv`, `l2_state.json`, `l2_timeseries.csv` | Read only |
| `mcp_server/data/history/` | `physical.json`, `cloud.json`, `power.json`, `resource.json` | Read only |
| `mcp_server/data/decisions/` | `<intent_id>_<agent>.json` | Written by the workers |

All data is synthetic. Only the classifier's web search returns real data.

## Test intents

| Request | Expected manager | Expected workers |
| --- | --- | --- |
| Enable detailed CSI and SRS reporting on cell-003 for 24 hours | L1 | physical (and cloud) |
| Export PHY traces from cell-003 to minio-edge-02 with 1 day retention | L1 | cloud (and physical) |
| Minimize power overnight on cell-001 | L2 | power (and resource) |
| Guarantee eMBB PRBs on cell-002 from 18:00 to midnight | L2 | resource (and power) |

A request unrelated to the RAN, such as "capital of finland", is rejected before it reaches a manager. The managers may sometimes choose a different worker than expected.

## Declaration of AI use

I used Claude Code and Perplexity to help write and debug the code, fix the environment versions, and draft this README. I tested the project myself and checked the outputs and logs.
