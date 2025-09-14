#!/usr/bin/env python3
"""
Context Sentinel for Aipha_1.1
Provides knowledge base management and agentic RAG capabilities
Based on Archon architecture for agent construction
"""

import json
import os
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List, Optional
import logging
import sqlite3
from dataclasses import dataclass, asdict
import hashlib

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%dT%H:%M:%SZ'
)
logger = logging.getLogger(__name__)


@dataclass
class KnowledgeEntry:
    """Represents a knowledge base entry"""
    id: str
    category: str
    title: str
    content: str
    metadata: Dict[str, Any]
    timestamp: str
    version: str
    embedding: Optional[List[float]] = None


@dataclass
class GlobalAgentState:
    """Global state for all agents in the system"""
    version: str
    timestamp: str
    system_status: str
    components: Dict[str, str]
    latest_proposal: Optional[Dict[str, Any]]
    proposal_evaluation: Optional[Dict[str, Any]]
    implementation_details: Optional[Dict[str, Any]]
    integration_status: Optional[Dict[str, Any]]


class ContextSentinel:
    """Context Sentinel provides knowledge base and memory management for Aipha_1.1"""
    
    def __init__(self, storage_path: str = "context_sentinel"):
        self.storage_path = Path(storage_path)
        self.knowledge_base_dir = self.storage_path / "knowledge_base"
        self.global_state_file = self.storage_path / "global_state" / "current_state.json"
        self.action_history_file = self.storage_path / "action_history" / "current_history.json"
        self.db_file = self.storage_path / "knowledge_base.db"
        
        # Ensure directories exist
        self.knowledge_base_dir.mkdir(parents=True, exist_ok=True)
        (self.storage_path / "global_state").mkdir(parents=True, exist_ok=True)
        (self.storage_path / "action_history").mkdir(parents=True, exist_ok=True)
        
        self._initialize_knowledge_base()
        self._initialize_global_state()
        self._initialize_action_history()
    
    def _initialize_knowledge_base(self):
        """Initialize the knowledge base database"""
        conn = sqlite3.connect(self.db_file)
        cursor = conn.cursor()
        
        # Create knowledge entries table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS knowledge_entries (
                id TEXT PRIMARY KEY,
                category TEXT NOT NULL,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                metadata TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                version TEXT NOT NULL,
                embedding TEXT
            )
        ''')
        
        # Create evaluation criteria table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS evaluation_criteria (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                weight REAL NOT NULL,
                description TEXT NOT NULL,
                examples_positive TEXT NOT NULL,
                examples_negative TEXT NOT NULL,
                category TEXT NOT NULL
            )
        ''')
        
        # Create code examples table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS code_examples (
                id TEXT PRIMARY KEY,
                component TEXT NOT NULL,
                language TEXT NOT NULL,
                code TEXT NOT NULL,
                description TEXT NOT NULL,
                tags TEXT NOT NULL,
                timestamp TEXT NOT NULL
            )
        ''')
        
        conn.commit()
        conn.close()
        
        logger.info("Knowledge base database initialized")
    
    def _initialize_global_state(self):
        """Initialize global agent state"""
        if not self.global_state_file.exists():
            initial_state = GlobalAgentState(
                version="1.1.0",
                timestamp=datetime.utcnow().isoformat() + 'Z',
                system_status="active",
                components={
                    "redesign_helper": "operational",
                    "context_sentinel": "operational",
                    "change_proposer": "ready",
                    "proposal_evaluator": "ready",
                    "codecraft_sage": "ready",
                    "meta_improver": "ready"
                },
                latest_proposal=None,
                proposal_evaluation=None,
                implementation_details=None,
                integration_status=None
            )
            
            self.update_global_state(asdict(initial_state))
            logger.info("Global state initialized")
    
    def _initialize_action_history(self):
        """Initialize action history"""
        if not self.action_history_file.exists():
            initial_action = {
                "timestamp": datetime.utcnow().isoformat() + 'Z',
                "action": "ContextSentinel: System initialized",
                "agent": "System",
                "component": "context_sentinel",
                "status": "success",
                "details": {
                    "message": "Context Sentinel initialized with knowledge base",
                    "version": "1.1.0"
                }
            }
            
            with open(self.action_history_file, 'w') as f:
                json.dump([initial_action], f, indent=2)
            
            logger.info("Action history initialized")
    
    def update_global_state(self, state_update: Dict[str, Any]) -> bool:
        """Update the global agent state"""
        try:
            current_state = self.get_global_state()
            current_state.update(state_update)
            current_state["timestamp"] = datetime.utcnow().isoformat() + 'Z'
            
            with open(self.global_state_file, 'w') as f:
                json.dump(current_state, f, indent=2)
            
            logger.info(f"Global state updated: {list(state_update.keys())}")
            self.record_action(f"GlobalState: Updated {list(state_update.keys())}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to update global state: {e}")
            return False
    
    def get_global_state(self) -> Dict[str, Any]:
        """Get current global agent state"""
        if self.global_state_file.exists():
            with open(self.global_state_file, 'r') as f:
                return json.load(f)
        return {}
    
    def record_action(self, action_description: str, agent: str = "ContextSentinel", 
                     component: str = "context_sentinel", status: str = "success",
                     details: Optional[Dict[str, Any]] = None) -> bool:
        """Record an action in the action history"""
        try:
            action = {
                "timestamp": datetime.utcnow().isoformat() + 'Z',
                "action": action_description,
                "agent": agent,
                "component": component,
                "status": status
            }
            
            if details:
                action["details"] = details
            
            # Load existing history
            history = []
            if self.action_history_file.exists():
                with open(self.action_history_file, 'r') as f:
                    history = json.load(f)
            
            # Add new action
            history.append(action)
            
            # Save updated history
            with open(self.action_history_file, 'w') as f:
                json.dump(history, f, indent=2)
            
            logger.info(f"Action recorded: {action_description}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to record action: {e}")
            return False
    
    def get_action_history(self) -> List[Dict[str, Any]]:
        """Get complete action history"""
        if self.action_history_file.exists():
            with open(self.action_history_file, 'r') as f:
                return json.load(f)
        return []
    
    def add_knowledge_entry(self, category: str, title: str, content: str,
                           metadata: Optional[Dict[str, Any]] = None,
                           version: str = "1.1.0") -> str:
        """Add a new knowledge entry to the knowledge base"""
        try:
            entry_id = hashlib.md5(f"{title}{datetime.utcnow().isoformat()}".encode()).hexdigest()[:12]
            
            entry = KnowledgeEntry(
                id=entry_id,
                category=category,
                title=title,
                content=content,
                metadata=metadata or {},
                timestamp=datetime.utcnow().isoformat() + 'Z',
                version=version
            )
            
            conn = sqlite3.connect(self.db_file)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO knowledge_entries (id, category, title, content, metadata, timestamp, version)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (
                entry.id,
                entry.category,
                entry.title,
                entry.content,
                json.dumps(entry.metadata),
                entry.timestamp,
                entry.version
            ))
            
            conn.commit()
            conn.close()
            
            logger.info(f"Knowledge entry added: {entry_id} - {title}")
            self.record_action(f"KnowledgeBase: Entry added - {title}", details={"entry_id": entry_id})
            
            return entry_id
            
        except Exception as e:
            logger.error(f"Failed to add knowledge entry: {e}")
            return ""
    
    def get_knowledge_entries(self, category: Optional[str] = None, 
                            limit: int = 100) -> List[KnowledgeEntry]:
        """Retrieve knowledge entries, optionally filtered by category"""
        try:
            conn = sqlite3.connect(self.db_file)
            cursor = conn.cursor()
            
            if category:
                cursor.execute('''
                    SELECT id, category, title, content, metadata, timestamp, version
                    FROM knowledge_entries
                    WHERE category = ?
                    ORDER BY timestamp DESC
                    LIMIT ?
                ''', (category, limit))
            else:
                cursor.execute('''
                    SELECT id, category, title, content, metadata, timestamp, version
                    FROM knowledge_entries
                    ORDER BY timestamp DESC
                    LIMIT ?
                ''', (limit,))
            
            entries = []
            for row in cursor.fetchall():
                entry = KnowledgeEntry(
                    id=row[0],
                    category=row[1],
                    title=row[2],
                    content=row[3],
                    metadata=json.loads(row[4]),
                    timestamp=row[5],
                    version=row[6]
                )
                entries.append(entry)
            
            conn.close()
            return entries
            
        except Exception as e:
            logger.error(f"Failed to retrieve knowledge entries: {e}")
            return []
    
    def add_evaluation_criteria(self, name: str, weight: float, description: str,
                               examples_positive: List[str], examples_negative: List[str],
                               category: str = "general") -> str:
        """Add evaluation criteria for proposal assessment"""
        try:
            criteria_id = hashlib.md5(f"{name}{category}".encode()).hexdigest()[:12]
            
            conn = sqlite3.connect(self.db_file)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO evaluation_criteria 
                (id, name, weight, description, examples_positive, examples_negative, category)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (
                criteria_id,
                name,
                weight,
                description,
                json.dumps(examples_positive),
                json.dumps(examples_negative),
                category
            ))
            
            conn.commit()
            conn.close()
            
            logger.info(f"Evaluation criteria added: {name} (weight: {weight})")
            self.record_action(f"Evaluation: Criteria added - {name}", details={"criteria_id": criteria_id})
            
            return criteria_id
            
        except Exception as e:
            logger.error(f"Failed to add evaluation criteria: {e}")
            return ""
    
    def get_evaluation_criteria(self, category: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get evaluation criteria, optionally filtered by category"""
        try:
            conn = sqlite3.connect(self.db_file)
            cursor = conn.cursor()
            
            if category:
                cursor.execute('''
                    SELECT id, name, weight, description, examples_positive, examples_negative, category
                    FROM evaluation_criteria
                    WHERE category = ?
                    ORDER BY weight DESC
                ''', (category,))
            else:
                cursor.execute('''
                    SELECT id, name, weight, description, examples_positive, examples_negative, category
                    FROM evaluation_criteria
                    ORDER BY weight DESC
                ''')
            
            criteria = []
            for row in cursor.fetchall():
                criteria.append({
                    "id": row[0],
                    "name": row[1],
                    "weight": row[2],
                    "description": row[3],
                    "examples_positive": json.loads(row[4]),
                    "examples_negative": json.loads(row[5]),
                    "category": row[6]
                })
            
            conn.close()
            return criteria
            
        except Exception as e:
            logger.error(f"Failed to retrieve evaluation criteria: {e}")
            return []
    
    def add_code_example(self, component: str, language: str, code: str,
                        description: str, tags: List[str]) -> str:
        """Add a code example to the knowledge base"""
        try:
            example_id = hashlib.md5(f"{component}{code[:50]}".encode()).hexdigest()[:12]
            
            conn = sqlite3.connect(self.db_file)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO code_examples (id, component, language, code, description, tags, timestamp)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (
                example_id,
                component,
                language,
                code,
                description,
                json.dumps(tags),
                datetime.utcnow().isoformat() + 'Z'
            ))
            
            conn.commit()
            conn.close()
            
            logger.info(f"Code example added: {example_id} for {component}")
            self.record_action(f"CodeExample: Example added for {component}", details={"example_id": example_id})
            
            return example_id
            
        except Exception as e:
            logger.error(f"Failed to add code example: {e}")
            return ""
    
    def search_code_examples(self, query: str, component: Optional[str] = None,
                           language: Optional[str] = None, limit: int = 10) -> List[Dict[str, Any]]:
        """Search for relevant code examples"""
        try:
            conn = sqlite3.connect(self.db_file)
            cursor = conn.cursor()
            
            sql_query = '''
                SELECT id, component, language, code, description, tags, timestamp
                FROM code_examples
                WHERE (code LIKE ? OR description LIKE ? OR tags LIKE ?)
            '''
            params = [f'%{query}%', f'%{query}%', f'%{query}%']
            
            if component:
                sql_query += ' AND component = ?'
                params.append(component)
            
            if language:
                sql_query += ' AND language = ?'
                params.append(language)
            
            sql_query += ' ORDER BY timestamp DESC LIMIT ?'
            params.append(limit)
            
            cursor.execute(sql_query, params)
            
            examples = []
            for row in cursor.fetchall():
                examples.append({
                    "id": row[0],
                    "component": row[1],
                    "language": row[2],
                    "code": row[3],
                    "description": row[4],
                    "tags": json.loads(row[5]),
                    "timestamp": row[6]
                })
            
            conn.close()
            return examples
            
        except Exception as e:
            logger.error(f"Failed to search code examples: {e}")
            return []
    
    def get_criteria_for_proposal_evaluation(self) -> List[Dict[str, Any]]:
        """Get evaluation criteria specifically for proposal evaluation"""
        return self.get_evaluation_criteria("proposal_evaluation")
    
    def add_default_evaluation_criteria(self):
        """Add default evaluation criteria for Aipha_1.1"""
        criteria = [
            {
                "name": "Claridad y Especificidad",
                "weight": 0.20,
                "description": "¿La propuesta es fácil de entender y describe los cambios de forma concreta?",
                "examples_positive": ["Define ATR period=X, tp_multiplier=Y", "Ajustar __init__ y label_events"],
                "examples_negative": ["Mejorar barreras", "Hacer que sea dinámico"],
                "category": "proposal_evaluation"
            },
            {
                "name": "Alineación Arquitectónica",
                "weight": 0.25,
                "description": "¿Se alinea con los principios de Capas Canónicas y Hive Logic de Aipha_0.4.1? ¿Respeta la Capa 3?",
                "examples_positive": ["Propone cambios solo en Capa 3", "Usa librerías permitidas"],
                "examples_negative": ["Sugiere modificar Capa 1 directamente sin justificación"],
                "category": "proposal_evaluation"
            },
            {
                "name": "Viabilidad Técnica",
                "weight": 0.20,
                "description": "¿Es implementable con las herramientas existentes (pandas, pandas-ta)? ¿Necesita dependencias nuevas y justificadas?",
                "examples_positive": ["Usa pandas-ta para ATR", "Detalla cómo se integrarían los parámetros"],
                "examples_negative": ["Propone una librería de ML compleja para un cambio simple"],
                "category": "proposal_evaluation"
            }
        ]
        
        for criterion in criteria:
            self.add_evaluation_criteria(
                name=criterion["name"],
                weight=criterion["weight"],
                description=criterion["description"],
                examples_positive=criterion["examples_positive"],
                examples_negative=criterion["examples_negative"],
                category=criterion["category"]
            )
    
    def verify_knowledge_base_integrity(self) -> bool:
        """Verify the integrity of the knowledge base"""
        try:
            conn = sqlite3.connect(self.db_file)
            cursor = conn.cursor()
            
            # Check tables exist
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
            tables = [row[0] for row in cursor.fetchall()]
            
            required_tables = ['knowledge_entries', 'evaluation_criteria', 'code_examples']
            for table in required_tables:
                if table not in tables:
                    logger.error(f"Missing table: {table}")
                    return False
            
            # Check for data corruption
            for table in required_tables:
                cursor.execute(f"PRAGMA integrity_check({table})")
                result = cursor.fetchone()
                if result and result[0] != 'ok':
                    logger.error(f"Integrity check failed for table: {table}")
                    return False
            
            conn.close()
            logger.info("Knowledge base integrity verified")
            return True
            
        except Exception as e:
            logger.error(f"Knowledge base integrity check failed: {e}")
            return False


# Example usage and testing
if __name__ == "__main__":
    # Initialize Context Sentinel
    sentinel = ContextSentinel()
    
    print(f"Global state: {sentinel.get_global_state()}")
    print(f"Action history entries: {len(sentinel.get_action_history())}")
    
    # Add default evaluation criteria
    sentinel.add_default_evaluation_criteria()
    
    # Add a knowledge entry
    entry_id = sentinel.add_knowledge_entry(
        category="architecture",
        title="Capas de Aipha_1.1",
        content="Aipha_1.1 se estructura en 5 capas principales...",
        metadata={"importance": "high", "layer": "architecture"}
    )
    print(f"Added knowledge entry: {entry_id}")
    
    # Add a code example
    example_id = sentinel.add_code_example(
        component="redesign_helper",
        language="python",
        code="def apply_atomic_update(proposal): ...",
        description="Example of atomic update application",
        tags=["atomic", "update", "protocol"]
    )
    print(f"Added code example: {example_id}")
    
    # Search for code examples
    examples = sentinel.search_code_examples("atomic update")
    print(f"Found {len(examples)} code examples")
    
    # Get evaluation criteria
    criteria = sentinel.get_evaluation_criteria()
    print(f"Evaluation criteria: {len(criteria)} items")
    
    print(f"Knowledge base integrity: {sentinel.verify_knowledge_base_integrity()}")