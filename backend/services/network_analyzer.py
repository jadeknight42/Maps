from typing import List, Dict, Set, Tuple
from collections import defaultdict
import re


class CompanyNetworkAnalyzer:
    def __init__(self):
        self.company_graph = defaultdict(lambda: defaultdict(list))
        self.company_attributes = {}

    def normalize_company_name(self, name: str) -> str:
        """
        Normalize company name for matching.

        Args:
            name: Raw company name

        Returns:
            Normalized company name
        """
        if not name:
            return ""

        # Convert to uppercase
        normalized = name.upper().strip()

        # Remove common suffixes
        suffixes = [
            r'\s+INC\.?$',
            r'\s+INCORPORATED$',
            r'\s+CORP\.?$',
            r'\s+CORPORATION$',
            r'\s+LLC\.?$',
            r'\s+LTD\.?$',
            r'\s+LIMITED$',
            r'\s+CO\.?$',
            r'\s+COMPANY$',
            r'\s+L\.P\.?$',
            r'\s+LP\.?$'
        ]

        for suffix in suffixes:
            normalized = re.sub(suffix, '', normalized, flags=re.IGNORECASE)

        # Remove extra whitespace
        normalized = re.sub(r'\s+', ' ', normalized).strip()

        return normalized

    def add_company(self, name: str, attributes: Dict = None):
        """
        Add a company to the network.

        Args:
            name: Company name
            attributes: Company attributes (location, industry, etc.)
        """
        normalized = self.normalize_company_name(name)

        if normalized not in self.company_attributes:
            self.company_attributes[normalized] = {
                'original_name': name,
                'variants': {name},
                'locations': set(),
                'contracts': [],
                'news_mentions': []
            }

        if attributes:
            for key, value in attributes.items():
                if key == 'location' and value:
                    self.company_attributes[normalized]['locations'].add(value)
                elif key in ['contract', 'news']:
                    if value:
                        self.company_attributes[normalized].get(f'{key}s', []).append(value)

    def add_relationship(self, company1: str, company2: str,
                        relationship_type: str, context: str = None,
                        strength: float = 1.0):
        """
        Add a relationship between two companies.

        Args:
            company1: First company name
            company2: Second company name
            relationship_type: Type of relationship
            context: Context or source of relationship
            strength: Relationship strength (0-1)
        """
        norm1 = self.normalize_company_name(company1)
        norm2 = self.normalize_company_name(company2)

        if norm1 and norm2 and norm1 != norm2:
            relationship = {
                'type': relationship_type,
                'context': context,
                'strength': strength
            }

            self.company_graph[norm1][norm2].append(relationship)
            self.company_graph[norm2][norm1].append(relationship)

    def get_company_network(self, company_name: str, depth: int = 1) -> Dict:
        """
        Get the network of companies connected to a given company.

        Args:
            company_name: Name of the company
            depth: How many degrees of separation to include

        Returns:
            Dictionary with nodes and edges
        """
        normalized = self.normalize_company_name(company_name)

        nodes = set()
        edges = []
        visited = set()

        def traverse(current: str, current_depth: int):
            if current_depth > depth or current in visited:
                return

            visited.add(current)
            nodes.add(current)

            if current in self.company_graph:
                for connected, relationships in self.company_graph[current].items():
                    nodes.add(connected)

                    for rel in relationships:
                        edges.append({
                            'source': current,
                            'target': connected,
                            'type': rel['type'],
                            'strength': rel['strength']
                        })

                    if current_depth < depth:
                        traverse(connected, current_depth + 1)

        traverse(normalized, 0)

        # Build node details
        node_details = []
        for node in nodes:
            attrs = self.company_attributes.get(node, {})
            node_details.append({
                'id': node,
                'name': attrs.get('original_name', node),
                'locations': list(attrs.get('locations', [])),
                'contract_count': len(attrs.get('contracts', [])),
                'news_count': len(attrs.get('news_mentions', []))
            })

        return {
            'nodes': node_details,
            'edges': edges
        }

    def get_full_network(self) -> Dict:
        """
        Get the complete company network.

        Returns:
            Dictionary with all nodes and edges
        """
        nodes = []
        edges = []
        processed_edges = set()

        for company in self.company_attributes:
            attrs = self.company_attributes[company]
            nodes.append({
                'id': company,
                'name': attrs.get('original_name', company),
                'locations': list(attrs.get('locations', [])),
                'contract_count': len(attrs.get('contracts', [])),
                'news_count': len(attrs.get('news_mentions', []))
            })

        for company1 in self.company_graph:
            for company2, relationships in self.company_graph[company1].items():
                edge_id = tuple(sorted([company1, company2]))

                if edge_id not in processed_edges:
                    processed_edges.add(edge_id)

                    # Aggregate relationship strength
                    total_strength = sum(rel['strength'] for rel in relationships)
                    types = list(set(rel['type'] for rel in relationships))

                    edges.append({
                        'source': company1,
                        'target': company2,
                        'types': types,
                        'strength': total_strength,
                        'count': len(relationships)
                    })

        return {
            'nodes': nodes,
            'edges': edges
        }

    def find_central_companies(self, top_n: int = 10) -> List[Tuple[str, int]]:
        """
        Find the most connected companies in the network.

        Args:
            top_n: Number of top companies to return

        Returns:
            List of (company_name, connection_count) tuples
        """
        connection_counts = {}

        for company in self.company_graph:
            connection_counts[company] = len(self.company_graph[company])

        sorted_companies = sorted(
            connection_counts.items(),
            key=lambda x: x[1],
            reverse=True
        )

        return sorted_companies[:top_n]

    def find_communities(self) -> List[Set[str]]:
        """
        Identify communities of closely connected companies.

        Returns:
            List of sets, each containing company names in a community
        """
        communities = []
        visited = set()

        def dfs(company: str, community: Set[str]):
            if company in visited:
                return
            visited.add(company)
            community.add(company)

            if company in self.company_graph:
                for connected in self.company_graph[company]:
                    dfs(connected, community)

        for company in self.company_attributes:
            if company not in visited:
                community = set()
                dfs(company, community)
                if len(community) > 1:
                    communities.append(community)

        return communities

    def get_statistics(self) -> Dict:
        """
        Get network statistics.

        Returns:
            Dictionary with various statistics
        """
        total_companies = len(self.company_attributes)
        total_relationships = sum(
            len(connections)
            for connections in self.company_graph.values()
        ) // 2  # Divide by 2 because relationships are bidirectional

        relationship_types = defaultdict(int)
        for connections in self.company_graph.values():
            for rels in connections.values():
                for rel in rels:
                    relationship_types[rel['type']] += 1

        companies_with_locations = sum(
            1 for attrs in self.company_attributes.values()
            if attrs.get('locations')
        )

        return {
            'total_companies': total_companies,
            'total_relationships': total_relationships,
            'companies_with_locations': companies_with_locations,
            'relationship_types': dict(relationship_types),
            'top_connected': self.find_central_companies(5)
        }
