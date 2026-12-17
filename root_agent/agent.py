#root_agent

from google.adk.agents import SequentialAgent, LoopAgent
from .intake_agent.agent import intake_agent
from .rag_classifier.agent import rag_classifier
from .critic_agent.agent import critic_agent
from .dispatcher_agent.agent import dispatcher_agent
from dotenv import load_dotenv
load_dotenv()


review_loop = LoopAgent(
    name="review_loop",
    sub_agents=[rag_classifier, critic_agent],
    max_iterations=3)

root_agent = SequentialAgent(
    name="root_agent",
    sub_agents=[intake_agent, review_loop, dispatcher_agent])