def has_dependency_cycle(adjacency: dict[str, list[str]]) -> bool:
    """Return True if a directed dependency graph contains any cycle."""
    visiting: set[str] = set()
    visited: set[str] = set()

    def dfs(node: str) -> bool:
        if node in visiting:
            return True
        if node in visited:
            return False
        visiting.add(node)
        for dep in adjacency.get(node, []):
            if dep in adjacency and dfs(dep):
                return True
        visiting.remove(node)
        visited.add(node)
        return False

    return any(dfs(node_id) for node_id in adjacency)
