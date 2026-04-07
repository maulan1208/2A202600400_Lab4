import os
from typing import Annotated
from typing_extensions import TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage
from tools import search_flights, search_hotels, calculate_budget
from langchain_google_genai import ChatGoogleGenerativeAI

from dotenv import load_dotenv

load_dotenv()

# 1. Đọc System Prompt
with open("system_prompt.txt", "r", encoding="utf-8") as f:
    SYSTEM_PROMPT = f.read()

# 2. Khai báo State
class AgentState(TypedDict):
    # add_messages giúp cộng dồn lịch sử hội thoại thay vì ghi đè
    messages: Annotated[list, add_messages]

# 3. Khởi tạo LLM và Tools
tools_list = [search_flights, search_hotels, calculate_budget] 
llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash")
llm_with_tools = llm.bind_tools(tools_list)

# 4. Agent Node
def agent_node (state: AgentState):
	messages = state ["messages"]
	if not isinstance (messages[0], SystemMessage):
		messages = [SystemMessage(content=SYSTEM_PROMPT) ] + messages

	response = llm_with_tools.invoke (messages)
	# === LOGGING ===
	if response.tool_calls:
		for tc in response.tool_calls:
			print (f"Gọi tool: {tc['name']} ({tc['args']})")
	else:
		print(f"Trả lời trực tiếp")

	return {"messages": [response]}


# 5. Xây dựng Graph
builder = StateGraph(AgentState)
builder.add_node("agent", agent_node)
builder.add_node("tools", ToolNode(tools_list))
builder.add_edge(START, "agent")

builder.add_conditional_edges("agent", tools_condition)

builder.add_edge("tools", "agent")

graph = builder.compile()

# 6. Chat loop (Giao diện dòng lệnh)
if __name__ == "__main__":
    print("=" * 60)
    print(" TravelBuddy – Trợ lý Du lịch Thông minh ") 
    print(" (Gõ 'quit' hoặc 'exit' để thoát chương trình)")
    print("=" * 60)

    thread_state = {"messages": []}

    while True:
        user_input = input("\n Bạn: ").strip()
        if not user_input:
            continue
        if user_input.lower() in ("quit", "exit", "q", "e"): 
            print("Cảm ơn bạn đã sử dụng TravelBuddy. Tạm biệt!")
            break

        print("\n TravelBuddy đang suy nghĩ...")
        thread_state["messages"].append(("user", user_input))
        
        result = graph.invoke(thread_state)
        thread_state["messages"] = result["messages"]
        final_message = result["messages"][-1]
        print(f"\n TravelBuddy:\n{final_message.content}")
        