#dispatcher agent to send intent to the layer managers

from google.adk.agents import LlmAgent
from google.adk.agents.remote_a2a_agent import RemoteA2aAgent, AGENT_CARD_WELL_KNOWN_PATH
from google.adk.tools.agent_tool import AgentTool
from root_agent.event_log import LOG_CALLBACKS
from root_agent.llm import get_model
from dotenv import load_dotenv
load_dotenv()


l1_manager = RemoteA2aAgent(
    name="l1_manager",
    agent_card=f"http://localhost:8101{AGENT_CARD_WELL_KNOWN_PATH}",
    description="Layer 1 manager: physical settings and cloud config")
l2_manager = RemoteA2aAgent(
    name="l2_manager",
    agent_card=f"http://localhost:8102{AGENT_CARD_WELL_KNOWN_PATH}",
    description="Layer 2 manager: power and resource control")


dispatcher_agent = LlmAgent(
    model=get_model(),
    name="dispatcher_agent",
    tools=[AgentTool(agent=l1_manager), AgentTool(agent=l2_manager)],
    instruction="""Intent: {intent_json}
Manager decision: {final_label}
First, check the "approved" field.
If approved is false, do not dispatch anything. Reply that the classification was not approved.
Build this fixed JSON and send it, unchanged, to the chosen manager tool:
{"intent_id": ..., "raw_text": ..., "goal": ..., "cells": [...], "constraints": [...], "manager": "L1" or "L2"}
If the decision is reject, send nothing and say why.
If a manager tool fails, returns an error, or returns empty output, reply exactly:
DISPATCH FAILED: <manager name> - <error or "no response">
Never say a manager accepted or completed anything unless it returned content.
Otherwise reply with the manager's answer.""", 
**LOG_CALLBACKS)