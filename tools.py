
def check_complexity(state):
    state["complexity"] = len(state.get("code", "")) % 10
    return state

def detect_issues(state):
    state["issues"] = state.get("complexity", 0) // 2
    return state

TOOL_REGISTRY = {
    "check_complexity": check_complexity,
    "detect_issues": detect_issues
}
