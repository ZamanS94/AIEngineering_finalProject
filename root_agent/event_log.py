import json, re, time
from pathlib import Path

LOG = Path("logs/events.jsonl")
ID = re.compile(r"intent-\d{8}-\d{6}")

def write(agent, event, detail, *texts):
    m = ID.search(" ".join(str(t) for t in texts))
    LOG.parent.mkdir(exist_ok=True)
    row = {"time": time.strftime("%H:%M:%S"), "intent_id": m.group(0) if m else "",
           "agent": agent, "event": event, "detail": str(detail)[:200]}
    with LOG.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row) + "\n")

def before_agent(callback_context):
    write(callback_context.agent_name, "AGENT_START", "",
          callback_context.user_content, callback_context.state.to_dict())

def after_agent(callback_context):
    write(callback_context.agent_name, "AGENT_DONE", "",
          callback_context.user_content, callback_context.state.to_dict())

def before_tool(tool, args, tool_context):
    kind = "A2A_CALL" if type(tool).__name__ == "AgentTool" else "MCP_CALL"
    write(tool_context.agent_name, kind, tool.name, args, tool_context.state.to_dict())

def after_tool(tool, args, tool_context, tool_response):
    kind = "A2A_REPLY" if type(tool).__name__ == "AgentTool" else "MCP_RESULT"
    write(tool_context.agent_name, kind, tool.name, args, tool_context.state.to_dict())

def after_model(callback_context, llm_response):
    gm = llm_response.grounding_metadata
    if gm and gm.web_search_queries:
        write(callback_context.agent_name, "GOOGLE_SEARCH", list(gm.web_search_queries),
              callback_context.state.to_dict())

LOG_CALLBACKS = dict(before_agent_callback=before_agent, after_agent_callback=after_agent,
                     before_tool_callback=before_tool, after_tool_callback=after_tool,
                     after_model_callback=after_model)