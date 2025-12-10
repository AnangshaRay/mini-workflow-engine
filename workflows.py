
def extract_functions(state, tools):
    state["functions"] = ["func1", "func2"]

def analyze_complexity(state, tools):
    tools["check_complexity"](state)

def detect_basic_issues(state, tools):
    tools["detect_issues"](state)
    state["quality_score"] = max(0, 10 - state["issues"])

def suggest_improvements(state, tools):
    state["suggestions"] = ["Refactor large functions"]

NODE_REGISTRY = {
    "extract": extract_functions,
    "analyze": analyze_complexity,
    "issues": detect_basic_issues,
    "suggest": suggest_improvements
}
