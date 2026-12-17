#last layer agent under L1 manager, cloud agent 

from google.adk.agents import LlmAgent
from google.adk.agents.remote_a2a_agent import RemoteA2aAgent, AGENT_CARD_WELL_KNOWN_PATH
from google.adk.a2a.utils.agent_to_a2a import to_a2a
from google.adk.tools.agent_tool import AgentTool
from google.adk.tools.mcp_tool import McpToolset, StreamableHTTPConnectionParams
from root_agent.llm import get_model
from root_agent.event_log import LOG_CALLBACKS
from dotenv import load_dotenv
load_dotenv()


physical_peer = RemoteA2aAgent(
    name="physical_agent",
    agent_card=f"http://localhost:8111{AGENT_CARD_WELL_KNOWN_PATH}",
    description="Physical settings: SSB, bandwidth, CSI/SRS reporting, PHY trace export")


root_agent = LlmAgent(
    model=get_model(),
    name="cloud_agent",
    description="Cloud config: storage targets, routes, export streams, retention",
    instruction="""You are the L1 Cloud Config Agent.
If a message starts with PEER_QUERY, answer in 2-3 sentences from your own data (storage ingest limits, route load). Call no other agent and write nothing.
Otherwise you got instructions from the L1 manager:
1. history_read('cloud') and learn from past outcomes.
2. kpi_query('l1_state') and read cloud_config (storage_targets, routes, export_streams).
3. Draft your change: choose a target, a route and a fallback target for each stream.
4. Call the physical_agent tool with 'PEER_QUERY: <your draft> Do you plan a higher PHY trace export rate?'. Ask once. Adjust your draft if the peer reports a problem.
5. If the peer tool returns an error or cannot be reached, do NOT write a decision. Reply: "status: failed, peer unreachable".
6. write_decision(intent_id, 'cloud', decision_json), where decision_json is
   {"cell_id": "all", "changes": {"streams": [{"stream": "kpm_metrics", "target": "minio-edge-02", "fallback_target": "minio-core-01", "route": "route-B", "retention_days": 30}]}, "rationale": "..."}
   If it returns errors, fix and call again.
7. Reply with the decision JSON and one line about what the peer said.
Rules: use only targets with status available and ingest_limit above total stream rate plus 20%; never use a route with loss above 0.2%; always set a fallback_target.""",
    tools=[McpToolset(connection_params=StreamableHTTPConnectionParams(url="http://localhost:8080/mcp"),
                      tool_filter=["kpi_query", "history_read", "write_decision"]),
           AgentTool(agent=physical_peer)],
    **LOG_CALLBACKS)


a2a_app = to_a2a(root_agent, host="localhost", port=8112, agent_card="root_agent/l1_manager/cloud_agent/agent-card.json")