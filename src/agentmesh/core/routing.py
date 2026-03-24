"""Semantic routing engine for AgentMesh."""

from typing import Dict, List, Set
from collections import defaultdict

from .protocol import AgentIdentity, Capability


class SemanticRouter:
    """Routes messages to agents based on capabilities."""
    
    def __init__(self):
        self.agents: Dict[str, AgentIdentity] = {}
        self.capability_index: Dict[str, Set[str]] = defaultdict(set)
    
    def register_agent(self, identity: AgentIdentity):
        """Register an agent with the router."""
        self.agents[identity.agent_id] = identity
        
        # Index by capabilities
        for cap in identity.capabilities:
            self.capability_index[cap.name].add(identity.agent_id)
    
    def unregister_agent(self, agent_id: str):
        """Unregister an agent."""
        if agent_id in self.agents:
            identity = self.agents[agent_id]
            
            # Remove from capability index
            for cap in identity.capabilities:
                self.capability_index[cap.name].discard(agent_id)
            
            del self.agents[agent_id]
    
    def find_agents(self, capabilities: List[str], 
                    match_all: bool = False) -> List[str]:
        """Find agents matching the given capabilities.
        
        Args:
            capabilities: List of capability names to match
            match_all: If True, agent must have all capabilities
        
        Returns:
            List of agent IDs matching the criteria
        """
        if not capabilities:
            return list(self.agents.keys())
        
        if match_all:
            # Find intersection of all capability sets
            result = None
            for cap in capabilities:
                agents_with_cap = self.capability_index.get(cap, set())
                if result is None:
                    result = agents_with_cap.copy()
                else:
                    result &= agents_with_cap
            return list(result) if result else []
        else:
            # Find union of all capability sets
            result = set()
            for cap in capabilities:
                result |= self.capability_index.get(cap, set())
            return list(result)
    
    def get_agent_capabilities(self, agent_id: str) -> List[str]:
        """Get capabilities for a specific agent."""
        if agent_id in self.agents:
            return [cap.name for cap in self.agents[agent_id].capabilities]
        return []
    
    def get_all_capabilities(self) -> Set[str]:
        """Get all known capabilities."""
        return set(self.capability_index.keys())
