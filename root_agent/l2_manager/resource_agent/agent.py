#resource management agent, under L2 manager

from google.adk.agents import LlmAgent
from google.adk.agents.remote_a2a_agent import RemoteA2aAgent, AGENT_CARD_WELL_KNOWN_PATH
from google.adk.a2a.utils.agent_to_a2a import to_a2a
from google.adk.tools.agent_tool import AgentTool
from google.adk.tools.mcp_tool import McpToolset, StreamableHTTPConnectionParams
from root_agent.event_log import LOG_CALLBACKS
from root_agent.llm import get_model
from dotenv import load_dotenv
load_dotenv()


power_peer = RemoteA2aAgent(
    name="power_agent",
    agent_card=f"http://localhost:8113{AGENT_CARD_WELL_KNOWN_PATH}",
    description="Power control: total tx power, SSB power, uplink P0 and alpha, sleep mode")


root_agent = LlmAgent(
    model=get_model(),
    name="resource_agent",
    description="Resource control: slice PRB shares and target PRB utilization",
    instruction="""You are the L2 Resource Control Agent.
If a message starts with PEER_QUERY, answer in 2-3 sentences from your own data (slice shares, PRB utilization). Call no other agent and write nothing.
Otherwise you got instructions from the L2 manager:
1. history_read('resource') and learn from past outcomes.
2. kpi_query('l2_state') and kpi_query('l2_timeseries') for the cell. Check prb_util_dl_pct in the time window.
3. Draft your change.
4. Call the power_agent tool with 'PEER_QUERY: <cell, time window, planned slice change>. Will you reduce power on this cell in that window?'. Ask once. Adjust your draft if the peer reports a problem.
5. If the peer tool returns an error or cannot be reached, do NOT write a decision. Reply: "status: failed, peer unreachable".
6. write_decision(intent_id, 'resource', decision_json), where decision_json is
   {"cell_id": "...", "changes": {"slices": {"eMBB": {"min_prb_pct": 65}, "URLLC": {"min_prb_pct": 10}, "mMTC": {"min_prb_pct": 5}}, "target_prb_util_pct": 80, "time_window": "18:00-22:00"}, "rationale": "..."}
   Use only the keys you change. If it returns errors, fix and call again.
7. Reply with the decision JSON and one line about what the peer said.
Rules: URLLC min_prb_pct at least 10; slice minimums add up to 100 or less; target_prb_util_pct 40 to 85; always give a time_window.""",
    tools=[McpToolset(connection_params=StreamableHTTPConnectionParams(url="http://localhost:8080/mcp"),
                      tool_filter=["kpi_query", "history_read", "write_decision"]),
           AgentTool(agent=power_peer)],
    **LOG_CALLBACKS)


a2a_app = to_a2a(root_agent, host="localhost", port=8114, agent_card="root_agent/l2_manager/resource_agent/agent-card.json")