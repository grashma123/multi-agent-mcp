from tool_selector import select_tool

user_request = input("Enter your request: ")

result = select_tool(user_request)

print("\nGemini Tool Selection:")
print(result)