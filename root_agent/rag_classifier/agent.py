#rag classifier agent to classify intent with the help of  google search

from google.adk.agents import LlmAgent
from google.adk.tools.mcp_tool import McpToolset, StreamableHTTPConnectionParams
from root_agent.event_log import LOG_CALLBACKS
from root_agent.llm import get_model
from dotenv import load_dotenv
load_dotenv()


rag_classifier = LlmAgent(
    model=get_model(),
    name="rag_classifier",
    tools=[McpToolset(
        connection_params=StreamableHTTPConnectionParams(url="http://localhost:8080/mcp"),
        tool_filter=["web_search"])],
    output_key="label",
    instruction="""Intent: {intent_json}
Critic's previous review (empty on the first pass): {final_label?}
Call web_search once to look up what RAN Layer 1 and Layer 2 configure.
If web_search returns an error, continue using the definitions below.
Here L1 = physical layer settings (SSB, bandwidth, reporting, PHY trace) plus cloud storage and routing of RAN data.
L2 = power control and resource/slice control.
If the critic's review says the previous choice was not approved, fix the problem it names.
Reply ONLY: {"manager": "L1" or "L2" or "both" or "reject", "reasoning": "...", "source": "<url from web_search, or 'built-in definitions'>"}""",
    **LOG_CALLBACKS)