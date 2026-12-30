import re

AMBIGUOUS = ('id', 'student', 'payment', 'q')

def sentences(text):
    return [s for s in re.split(r'(?<=[.!?])\s+', text.strip()) if s]

def lint_tool(tool):
    problems = []
    name = tool.name
    if not re.fullmatch(r'[a-z]+(_[a-z]+)+', name):
        problems.append('name should be prefix_action in snake case: ' + name)
    if len(sentences(tool.description or '')) < 3:
        problems.append(name + ': description needs at least three sentences')
    for param, spec in tool.input_schema['properties'].items():
        if 'description' not in spec:
            problems.append(name + ': parameter ' + param + ' has no description')
        if param in AMBIGUOUS:
            problems.append(name + ': parameter name ' + param + ' is ambiguous')
    return problems

def lint_all(tools):
    return [problem for tool in tools for problem in lint_tool(tool)]