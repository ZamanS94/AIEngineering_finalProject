#last layer agent under L1 manager, physical agent 

from google.adk.agents import LlmAgent
from google.adk.agents.remote_a2a_agent import RemoteA2aAgent, AGENT_CARD_WELL_KNOWN_PATH
from google.adk.a2a.utils.agent_to_a2a import to_a2a
from google.adk.tools.agent_tool import AgentTool
from google.adk.tools.mcp_tool import McpToolset, StreamableHTTPConnectionParams
from root_agent.llm import get_model
from root_agent.event_log import LOG_CALLBACKS
from dotenv import load_dotenv
load_dotenv()


cloud_peer = RemoteA2aAgent(
    name="cloud_agent",
    agent_card=f"http://localhost:8112{AGENT_CARD_WELL_KNOWN_PATH}",
    description="Cloud config: storage targets, routes, export streams, retention")


root_agent = LlmAgent(
    model=get_model(),
    name="physical_agent",
    description="Physical settings: SSB, bandwidth, CSI/SRS reporting, PHY trace export",
    instruction="""You are the L1 Physical Agent.
If a message starts with PEER_QUERY, answer in 2-3 sentences from your own data. Call no other agent and write nothing.
Otherwise you got instructions from the L1 manager:
1. history_read('physical') and learn from past outcomes.
2. kpi_query('l1_state') and kpi_query('l1_timeseries') for the cell.
3. Draft your change.
4. Call the cloud_agent tool with 'PEER_QUERY: <your draft change and rate>. Do you plan lower storage capacity or route changes for the PHY trace export?'. Ask once. Adjust your draft if the peer reports a problem.
5. If the peer tool returns an error or cannot be reached, do NOT write a decision. Reply: "status: failed, peer unreachable".
6. write_decision(intent_id, 'physical', decision_json), where decision_json is
   {"cell_id": "...", "changes": {"csi_report_period_ms": 10, "phy_trace_granularity": "sampled", "phy_trace_export_mbps": 30, "valid_for_hours": 24}, "rationale": "..."}
   Use only the keys you change. If it returns errors, fix and call again.
7. Reply with the decision JSON and one line about what the peer said.
Rules: phy_trace_export_mbps 0 to 80; ssb_period_ms is 5, 10 or 20; always set valid_for_hours for temporary changes.""",
    tools=[McpToolset(connection_params=StreamableHTTPConnectionParams(url="http://localhost:8080/mcp"),
                      tool_filter=["kpi_query", "history_read", "write_decision"]),
           AgentTool(agent=cloud_peer)],
    **LOG_CALLBACKS)


a2a_app = to_a2a(root_agent, host="localhost", port=8111, agent_card="root_agent/l1_manager/physical_agent/agent-card.json")