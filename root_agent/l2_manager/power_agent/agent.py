#power management agent, under L2 manager 

from google.adk.agents import LlmAgent
from google.adk.agents.remote_a2a_agent import RemoteA2aAgent, AGENT_CARD_WELL_KNOWN_PATH
from google.adk.a2a.utils.agent_to_a2a import to_a2a
from google.adk.tools.agent_tool import AgentTool
from google.adk.tools.mcp_tool import McpToolset, StreamableHTTPConnectionParams
from root_agent.event_log import LOG_CALLBACKS
from root_agent.llm import get_model
from dotenv import load_dotenv
load_dotenv()


resource_peer = RemoteA2aAgent(
    name="resource_agent",
    agent_card=f"http://localhost:8114{AGENT_CARD_WELL_KNOWN_PATH}",
    description="Resource control: slice PRB shares and target PRB utilization")


root_agent = LlmAgent(
    model=get_model(),
    name="power_agent",
    description="Power control: total tx power, SSB power, uplink P0 and alpha, sleep mode",
    instruction="""You are the L2 Power Control Agent.
If a message starts with PEER_QUERY, answer in 2-3 sentences from your own data (planned power cuts, cell load). Call no other agent and write nothing.
Otherwise you got instructions from the L2 manager:
1. history_read('power') and learn from past outcomes.
2. kpi_query('l2_state') and kpi_query('l2_timeseries') for the cell. Find the hours with low prb_util_dl_pct.
3. Draft your change for those hours only.
4. Call the resource_agent tool with 'PEER_QUERY: <cell, time window, planned power change>. Do you plan load or slice changes in that window?'. Ask once. Adjust your draft if the peer reports a problem.
5. If the peer tool returns an error or cannot be reached, do NOT write a decision. Reply: "status: failed, peer unreachable".
6. write_decision(intent_id, 'power', decision_json), where decision_json is
   {"cell_id": "...", "changes": {"total_tx_power_dbm": 40, "cell_sleep_mode": "light", "time_window": "00:00-05:00", "expected_energy_saving_pct": 8}, "rationale": "..."}
   Use only the keys you change. If it returns errors, fix and call again.
7. Reply with the decision JSON and one line about what the peer said.
Rules: total_tx_power_dbm 34 to 46; cut power only in low-load hours; always give a time_window; avoid deep sleep if load in the window is above 30%; check history for failed cuts on the same cell.""",
    tools=[McpToolset(connection_params=StreamableHTTPConnectionParams(url="http://localhost:8080/mcp"),
                      tool_filter=["kpi_query", "history_read", "write_decision"]),
           AgentTool(agent=resource_peer)],
    **LOG_CALLBACKS)


a2a_app = to_a2a(root_agent, host="localhost", port=8113, agent_card="root_agent/l2_manager/power_agent/agent-card.json")