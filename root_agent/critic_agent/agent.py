#critic agent to critic the decison of the rag classifier. 

from google.adk.agents import LlmAgent
from google.adk.tools.tool_context import ToolContext
from root_agent.event_log import LOG_CALLBACKS
from root_agent.llm import get_model
from dotenv import load_dotenv
load_dotenv()


def exit_loop(tool_context: ToolContext):
    """Call this when the proposed manager choice is correct, to end the review loop."""
    tool_context.actions.escalate = True
    return {}


critic_agent = LlmAgent(
    model=get_model(),
    name="critic_agent",
    output_key="final_label",
    tools=[exit_loop],
    instruction="""Intent: {intent_json}
Proposed: {label}
Check that the manager choice fits the intent.
Layer 1 (L1) owns physical settings (SSB, bandwidth, CSI/SRS reporting, PHY trace export) and cloud configuration (storage targets, routes, export streams, retention).
Layer 2 (L2) owns power control (TX power, sleep modes) and resource control (slices, PRB shares, target utilization).
Use "reject" only for requests unrelated to RAN or cloud config.
If the proposal is correct, call exit_loop, then reply.
If it is wrong, do not call exit_loop. Say exactly what is wrong so the classifier can fix it.
Always reply ONLY: {"manager": "L1" or "L2" or "both" or "reject", "approved": true or false, "reason": "..."}
Here "manager" is your own best choice.""",
**LOG_CALLBACKS)