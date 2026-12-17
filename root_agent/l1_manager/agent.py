#L1 manager that handles two sub-agents 

from google.adk.agents import LlmAgent
from google.adk.agents.remote_a2a_agent import RemoteA2aAgent, AGENT_CARD_WELL_KNOWN_PATH
from google.adk.a2a.utils.agent_to_a2a import to_a2a
from google.adk.tools.agent_tool import AgentTool
from root_agent.event_log import LOG_CALLBACKS
from root_agent.llm import get_model
from dotenv import load_dotenv
load_dotenv()


physical_agent = RemoteA2aAgent(
    name="physical_agent",
    agent_card=f"http://localhost:8111{AGENT_CARD_WELL_KNOWN_PATH}",
    description="Physical settings: SSB, bandwidth, CSI/SRS reporting, PHY trace export")
cloud_agent = RemoteA2aAgent(
    name="cloud_agent",
    agent_card=f"http://localhost:8112{AGENT_CARD_WELL_KNOWN_PATH}",
    description="Cloud config: storage targets, routes, export streams, retention")


root_agent = LlmAgent(
    model=get_model(),
    name="l1_manager",
    description="Layer 1 manager",
    tools=[AgentTool(agent=physical_agent), AgentTool(agent=cloud_agent)],
    instruction="""You get an intent JSON from the root agent.
1. Decide which worker is affected: physical_agent, cloud_agent, or both.
2. For each affected worker, write ONE specific instruction: intent_id, cell, what to change, constraints,
   and the sentence "Check with your peer (<name>) before deciding."
   If a worker is not changed but its peer depends on it, send it a status-only instruction.
3. Call each worker tool with its instruction.
4. Reply with one line per worker: name, decision summary, status. If a worker reports a problem or did not write a decision, say so.""",
    **LOG_CALLBACKS)


a2a_app = to_a2a(root_agent, host="localhost", port=8101, agent_card="root_agent/l1_manager/agent-card.json")